"""HTTP API and the site: public pages (findings, registry, method) and the
workbench (ledger, evidence, reports). Static HTML, no build step.

    uvicorn carbonx.api.main:app --reload     # http://127.0.0.1:8000

No authentication: a local research prototype (multi-role RBAC is out of
scope). The actor recorded in the audit trail is the X-Actor header.
"""

import csv
import json
import logging
import queue
import time
from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal, cast

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from carbonx.compliance import entitlement as compliance
from carbonx.compliance import form_a as form_a_draft
from carbonx.compliance import form_i as form_i_draft
from carbonx.compliance.baseline import set_baseline
from carbonx.compliance.boundary import tag_activity
from carbonx.db import url as database_url
from carbonx.engine import demo
from carbonx.engine.calculate import (
    calculate,
    edit_activity,
    record_activity,
    set_audit_context,
)
from carbonx.engine.exceptions import exceptions
from carbonx.engine.meters import declare_meter
from carbonx.engine.production import record_production, set_equivalence
from carbonx.engine.provenance import attestation, coverage, plain, provenance
from carbonx.engine.report import EngineVersionMismatch, generate_report, regenerate
from carbonx.evidence import anchor
from carbonx.evidence.store import store_document
from carbonx.extraction import review
from carbonx.factors.registry import FactorNotFound, Policy
from carbonx.ingest import activity_csv
from carbonx.lifecycle import registry as credits
from carbonx.lifecycle.automaton import DELTA, TERMINAL, State, Symbol
from carbonx.materiality.assess import TRIGGERS, assess
from carbonx.sampling import pps
from carbonx.uncertainty.propagate import for_report
from carbonx.units.core import DimensionError
from carbonx.units.lang import LangError, run

URL = database_url()
MAX_UPLOAD = 20 * 1024 * 1024
STATIC = Path(__file__).with_name("static")
ROOT = Path(__file__).resolve().parents[3]
FUELS = ROOT / "data" / "bee" / "fuel_factors.csv"
FIGURES = ROOT / "docs" / "figures"   # written by scripts/rq1_materiality.py, rq2_deltas.py
PAGES = {"findings", "registry", "method", "ledger", "evidence", "reports", "sampling", "console", "calculator"}

app = FastAPI(title="CarbonX", version="0.1.0")


@app.middleware("http")
async def revalidate_pages(request: Request, call_next: Any) -> Any:
    """Pages, scripts and figures are small and change between runs: make the
    browser check with the server each time (a cheap 304) instead of showing
    a stale copy. API responses are left alone."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/static", StaticFiles(directory=STATIC), name="static")
if FIGURES.is_dir():
    app.mount("/figures", StaticFiles(directory=FIGURES), name="figures")


def connect() -> psycopg.Connection:
    """Fail fast and say why: a page must not hang because Postgres is down."""
    try:
        return psycopg.connect(URL, connect_timeout=3)
    except psycopg.OperationalError as e:
        raise HTTPException(503, "the database is not reachable; start it and "
                                 "reload this page") from e


# Opening a connection costs far more than a query (about a second on the
# Windows development machine, where each backend is a new process), so a few
# idle ones are kept. Safe to reuse: everything a request sets (audit actor and
# reason, the transaction-time floor, the write lock) is transaction-local.
# ponytail: a LIFO of four, no psycopg_pool dependency; swap it in if this
# ever serves more than a demo.
_idle: queue.LifoQueue[psycopg.Connection] = queue.LifoQueue(maxsize=4)


def _checkout() -> psycopg.Connection:
    while True:
        try:
            conn = _idle.get_nowait()
        except queue.Empty:
            return connect()
        try:   # an idle connection dies if the database restarts; do not hand it out
            conn.execute("SELECT 1")
            conn.rollback()
            return conn
        except psycopg.Error:
            conn.close()


def db() -> Iterator[psycopg.Connection]:
    conn = _checkout()
    try:
        yield conn
        conn.commit()       # commits on success, rolls back on error
    except BaseException:
        conn.rollback()
        raise
    finally:
        try:
            if conn.closed or conn.broken:
                raise queue.Full
            _idle.put_nowait(conn)
        except queue.Full:
            conn.close()


Conn = Annotated[psycopg.Connection, Depends(db)]
Actor = Annotated[str, Header(alias="X-Actor")]


def _fail(e: Exception) -> HTTPException:
    if isinstance(e, psycopg.errors.ExclusionViolation):
        return HTTPException(409, "a record already exists for this facility, "
                                  "type and period: correct it instead")
    if isinstance(e, psycopg.errors.ForeignKeyViolation):
        return HTTPException(400, "that refers to a facility, document or record "
                                  "that does not exist")
    status = 404 if isinstance(e, LookupError) and not isinstance(e, FactorNotFound) else 400
    return HTTPException(status, f"{type(e).__name__}: {e}")


EXPECTED = (ValueError, LookupError, DimensionError, LangError, EngineVersionMismatch,
            psycopg.errors.ExclusionViolation, psycopg.errors.ForeignKeyViolation)


class ActivityIn(BaseModel):
    facility_id: int
    activity_type: str = "grid_electricity"
    period_start: date
    period_end: date  # exclusive
    quantity: Decimal = Field(ge=0)
    unit: str = "kWh"
    document_id: int | None = None
    # Fuel activities ('fuel.<slug>') only: net calorific value and oxidation.
    ncv: Decimal | None = Field(default=None, gt=0)
    ncv_unit: str | None = None
    oxidation_factor: Decimal = Field(default=Decimal(1), gt=0, le=1)
    meter_id: int | None = None
    policy: Policy = Policy.VINTAGE_MATCHED
    baseline_year: str | None = None


class CorrectionIn(BaseModel):
    quantity: Decimal = Field(ge=0)
    reason: str = Field(min_length=1)
    baseline_year: str | None = None


access = logging.getLogger("carbonx.access")
if not access.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    access.addHandler(_h)
    access.setLevel(logging.INFO)


@app.middleware("http")
async def log_requests(request: Request, call_next: Any) -> Any:
    """One line per request: time, actor, method, path, status, milliseconds."""
    t0 = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        if request.url.path != "/health":
            access.info("%s %s %s %s %.0fms", request.headers.get("x-actor", "-"), request.method, request.url.path, status,
                        (time.perf_counter() - t0) * 1000)


@app.get("/health", include_in_schema=False)
def health() -> Any:
    """Liveness plus a database round trip, for Docker and any host's health check."""
    try:
        with psycopg.connect(URL, connect_timeout=3) as c:
            c.execute("SELECT 1")
    except psycopg.Error as e:
        raise HTTPException(503, f"database unreachable: {type(e).__name__}") from e
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/{name}", include_in_schema=False)
def page(name: str) -> FileResponse:
    if name not in PAGES:
        raise HTTPException(404, "no such page")
    return FileResponse(STATIC / f"{name}.html")


@app.get("/api/factors")
def factors(conn: Conn, factor_key: str | None = None) -> list[dict[str, Any]]:
    """Without factor_key: the all-India grid series in the registry. With one:
    every published value of that series, by year and version."""
    with conn.cursor(row_factory=dict_row) as cur:
        if factor_key is None:
            return cur.execute(
                "SELECT factor_key, count(*) AS observations FROM emission_factor"
                " WHERE geography = 'IN' AND factor_key LIKE 'grid.%%'"
                " GROUP BY factor_key ORDER BY factor_key").fetchall()
        return plain(cur.execute(
            "SELECT lower(f.valid_time) AS fy_start, f.value,"
            " f.numerator_unit || '/' || f.denominator_unit AS unit,"
            " s.version_label, s.version_ordinal, s.published_on, s.source_url"
            " FROM emission_factor f JOIN factor_source s USING (source_id)"
            " WHERE f.geography = 'IN' AND f.factor_key = %s"
            " ORDER BY lower(f.valid_time), s.version_ordinal", (factor_key,)).fetchall())


class ProgramIn(BaseModel):
    program: str = Field(max_length=2000)


@app.post("/api/typecheck")
def typecheck(body: ProgramIn) -> dict[str, Any]:
    """Type-check and evaluate a program in the calculation language. A
    rejection is an answer, not a failure, so it is returned with status 200."""
    try:
        env = run(body.program)
    except (DimensionError, LangError) as e:
        return {"ok": False, "error": type(e).__name__, "message": str(e)}
    return {"ok": True, "bindings": [
        {"name": n, "exact": str(q.value), "value": f"{float(q.value):.9g}",
         "unit": q.unit.name} for n, q in env.items()]}


@app.get("/api/lifecycle")
def lifecycle() -> dict[str, Any]:
    """The credit automaton, as data: the page steps through this table."""
    return {"states": list(State), "symbols": list(Symbol), "initial": State.NONE,
            "terminal": sorted(TERMINAL),
            "delta": [{"from": s, "symbol": a, "to": t} for (s, a), t in DELTA.items()]}


@app.get("/api/facilities")
def facilities(conn: Conn) -> list[dict[str, Any]]:
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute(
            "SELECT f.facility_id, f.name, f.state, o.org_id, o.name AS organisation"
            " FROM facility f JOIN organisation o USING (org_id)"
            " ORDER BY f.facility_id").fetchall()


@app.get("/api/fuels")
def fuels() -> list[dict[str, str]]:
    """BEE Annexure IV fuels, for activity type 'fuel.<slug>'."""
    with FUELS.open(encoding="utf-8") as fh:
        return [{"slug": r["slug"], "fuel": r["fuel"],
                 "co2e_t_per_tj": r["co2e_t_per_tj"]} for r in csv.DictReader(fh)]


@app.get("/api/policies")
def policies() -> list[str]:
    return [p.value for p in Policy]


@app.post("/api/documents")
async def upload(
    request: Request, conn: Conn, filename: str,
    doc_type: str = "electricity_bill", facility_id: int | None = None,
    x_actor: Actor = "workbench",
) -> dict[str, Any]:
    """Raw file bytes as the request body (no multipart dependency needed)."""
    data = await request.body()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, f"document larger than {MAX_UPLOAD} bytes")
    try:
        set_audit_context(conn, x_actor, None)
        d = store_document(conn, data=data, filename=filename, doc_type=doc_type,
                           facility_id=facility_id,
                           mime_type=request.headers.get("content-type"))
    except EXPECTED as e:
        raise _fail(e) from e
    return plain(d.__dict__)


@app.post("/api/activities")
def create_activity(body: ActivityIn, conn: Conn,
                    x_actor: Actor = "workbench") -> dict[str, Any]:
    try:
        # One transaction for both: an activity whose calculation fails (e.g. no
        # factor under this policy) must not be left behind. The dependency's
        # own commit cannot be relied on here: FastAPI turns HTTPException into
        # a response before the dependency exits, so it would commit.
        with conn.transaction():
            activity_id = record_activity(
                conn, facility_id=body.facility_id, activity_type=body.activity_type,
                period_start=body.period_start, period_end=body.period_end,
                quantity=body.quantity, unit=body.unit, document_id=body.document_id,
                actor=x_actor, ncv=body.ncv, ncv_unit=body.ncv_unit,
                oxidation_factor=body.oxidation_factor, meter_id=body.meter_id)
            c = calculate(conn, activity_id, body.policy,
                          baseline_year=body.baseline_year)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"activity_id": activity_id, "calculation_id": c.calculation_id,
            "tco2e": format(c.tco2e, "f")}


@app.get("/api/activity-csv/template")
def activity_csv_template() -> FileResponse:
    return FileResponse(ROOT / "data" / "templates" / "activity_template.csv", media_type="text/csv",
                        filename="carbonx_activity_template.csv")


@app.post("/api/activity-csv")
async def import_activity_csv(request: Request, conn: Conn, dry_run: bool = True,
                              x_actor: Actor = "workbench") -> dict[str, Any]:
    """Months of activity and production from a CSV (body = the file). Every row is checked first; with dry_run
    nothing is written, otherwise all rows are written in one transaction or none are. A period crossing 31 March is
    split by days, and the reason recorded for each part says so."""
    raw = await request.body()
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "file too large")
    try:
        rows = activity_csv.parse(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, csv.Error) as e:
        raise HTTPException(400, f"not a readable CSV: {e}") from e
    if not rows:
        raise HTTPException(400, "the file has no rows")
    bad = {i: p for i, r in enumerate(rows, start=2) if (p := activity_csv.problems(r))}
    unknown: list[int] = []
    if not bad:
        wanted = sorted({int(r["facility_id"]) for r in rows})
        known = {f for (f,) in conn.execute("SELECT facility_id FROM facility WHERE facility_id = ANY(%s)", (wanted,))}
        unknown = [f for f in wanted if f not in known]
    parts = 0 if bad else sum(len(activity_csv.split_at_fy(r)) for r in rows)
    out: dict[str, Any] = {"rows": len(rows), "rows_after_split": parts, "dry_run": dry_run,
                           "problems": [{"line": i, "problems": p} for i, p in bad.items()]
                           + [{"line": 0, "problems": [f"no such facility: {unknown}"]}] * bool(unknown),
                           "loaded": []}
    if bad or unknown or dry_run:
        return out
    try:
        out["loaded"] = activity_csv.load(conn, rows, actor=x_actor, reason="monthly figures imported from CSV")
    except EXPECTED as e:
        raise _fail(e) from e
    return out


@app.patch("/api/activities/{activity_id}")
def correct_activity(activity_id: int, body: CorrectionIn, conn: Conn,
                     x_actor: Actor = "workbench") -> dict[str, Any]:
    try:
        new_id, calcs = edit_activity(conn, activity_id, quantity=body.quantity,
                                      reason=body.reason, actor=x_actor,
                                      baseline_year=body.baseline_year)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"activity_id": new_id, "calculations": [
        {"calculation_id": c.calculation_id, "policy": c.policy.value,
         "tco2e": format(c.tco2e, "f")} for c in calcs]}


@app.get("/api/emissions")
def emissions(conn: Conn, facility_id: Annotated[int | None, Query()] = None,
              ) -> list[dict[str, Any]]:
    """Current ledger: one row per current calculation."""
    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute("""
            SELECT l.calculation_id, l.facility_id, f.name AS facility, l.scope,
                   lower(l.period) AS period_start, upper(l.period) AS period_end,
                   l.tco2e, a.activity_id, a.activity_type, a.quantity, a.unit,
                   p.code AS policy, a.document_id
            FROM ledger_entry l
            JOIN calculation c USING (calculation_id)
            JOIN activity a ON a.activity_id = c.activity_id
            JOIN facility f ON f.facility_id = l.facility_id
            JOIN resolution_policy p ON p.policy_id = c.policy_id
            WHERE upper_inf(l.system_time_range)
              AND (%(f)s::bigint IS NULL OR l.facility_id = %(f)s)
            ORDER BY lower(l.period), l.calculation_id""", {"f": facility_id}).fetchall()
    return plain(rows)


@app.get("/api/calculations/{calculation_id}/provenance")
def calculation_provenance(calculation_id: int, conn: Conn) -> dict[str, Any]:
    try:
        return provenance(conn, calculation_id)
    except LookupError as e:
        raise _fail(e) from e


class ReportIn(BaseModel):
    org_id: int
    compliance_year: str = "FY2025-26"
    policy: Policy = Policy.VINTAGE_MATCHED
    baseline_year: str | None = None


def _report_summary(output: str, report_id: int, sha256: str) -> dict[str, Any]:
    out = json.loads(output)
    return {"report_id": report_id, "policy": out["policy"], "as_of": out["as_of"],
            "total_tco2e": out["totals"]["total_tco2e"], "gei": out["gei"],
            "facilities": out["facilities"], "unresolved": len(out["unresolved"]),
            "sha256": sha256}


class WordIn(BaseModel):
    symbols: list[Symbol] = Field(max_length=20)


@app.post("/api/lifecycle/try")
def lifecycle_try(body: WordIn) -> dict[str, Any]:
    """Run a sequence against the database's own triggers (migration 0009), on a
    throwaway credit between two throwaway organisations. Always rolled back.
    Stops at the first move the database refuses and returns its message."""
    steps: list[dict[str, Any]] = []
    with connect() as conn:
        try:
            orgs = [conn.execute("INSERT INTO organisation (name) VALUES (%s)"
                                 " RETURNING org_id", (f"lifecycle demo {i}",)
                                 ).fetchone()[0] for i in (1, 2)]  # type: ignore[index]
            credit_id = credits.create_credit(conn, "FY2025-26", Decimal(1))
            holder = 1  # index into orgs; a transfer goes to the other one
            for symbol in body.symbols:
                try:
                    with conn.transaction():
                        moves = symbol in (Symbol.ISSUE, Symbol.TRANSFER)
                        if moves:
                            holder = 1 - holder
                        state = credits.apply(conn, credit_id, symbol,
                                              orgs[holder] if moves else None)
                except psycopg.errors.RaiseException as e:
                    message = (e.diag.message_primary or str(e)).replace(
                        f"credit {credit_id}: ", "")
                    steps.append({"symbol": symbol, "ok": False, "error": message})
                    break
                steps.append({"symbol": symbol, "ok": True, "state": state})
        finally:
            conn.rollback()
    return {"steps": steps, "accepted": all(s["ok"] for s in steps)}


@app.get("/api/reports")
def list_reports(conn: Conn) -> list[dict[str, Any]]:
    """Stored reports, newest first."""
    with conn.cursor(row_factory=dict_row) as cur:
        rows = cur.execute(
            "SELECT r.report_id, o.name AS organisation, r.compliance_year,"
            " p.code AS policy, r.as_of, r.total_tco2e, r.gei,"
            " r.output_sha256 AS sha256, r.output FROM report r"
            " JOIN organisation o USING (org_id)"
            " JOIN resolution_policy p USING (policy_id)"
            " ORDER BY r.report_id DESC LIMIT 100").fetchall()
    for r in rows:   # why there is no intensity, per facility, from the report itself
        facilities = json.loads(r.pop("output")).get("facilities", [])
        r["gei_unit"] = facilities[0]["gei_unit"] if len(facilities) == 1 else None
        r["gei_withheld_because"] = sorted(
            {f["gei_withheld_because"] for f in facilities if f["gei_withheld_because"]})
        if len(facilities) > 1 and not r["gei_withheld_because"]:
            r["gei_withheld_because"] = [
                f"intensity is per facility; this report covers {len(facilities)}"]
    return plain(rows)


@app.post("/api/reports")
def create_report(body: ReportIn, conn: Conn,
                  x_actor: Actor = "workbench") -> dict[str, Any]:
    """Generate and store a report AS OF now (immutable, hashed)."""
    try:
        set_audit_context(conn, x_actor, None)
        r = generate_report(conn, body.org_id, body.compliance_year, body.policy,
                            body.baseline_year)
    except EXPECTED as e:
        raise _fail(e) from e
    return _report_summary(r.output, r.report_id, r.sha256)


@app.get("/api/reports/{report_id}/uncertainty")
def report_uncertainty(report_id: int, conn: Conn) -> dict[str, Any]:
    """The band from published factor ranges only (IPCC 2006). Emissions whose
    factor has no published range are reported as `unquantified`, not guessed."""
    try:
        b = for_report(conn, report_id)
    except EXPECTED as e:
        raise _fail(e) from e
    return plain({"total": b.total, "low": b.low, "high": b.high,
                  "low_if_independent": b.low_if_independent,
                  "high_if_independent": b.high_if_independent,
                  "unquantified": b.unquantified, "unmetered": b.unmetered,
                  "basis": list(b.basis)})


class MaterialityIn(BaseModel):
    trigger_type: str = "factor_supersession"


@app.get("/api/materiality-triggers")
def materiality_triggers() -> list[str]:
    return sorted(TRIGGERS)


@app.post("/api/reports/{report_id}/materiality")
def report_materiality(report_id: int, body: MaterialityIn, conn: Conn,
                       x_actor: Actor = "workbench") -> dict[str, Any]:
    """Compare a stored report with the same report computed now, against the
    5% threshold, and store the assessment with a drafted disclosure."""
    try:
        a = assess(conn, report_id, body.trigger_type, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return plain(a.__dict__)


class DemoIn(BaseModel):
    org_id: int
    compliance_year: str = "FY2025-26"


@app.post("/api/demo/reproducibility")
def demo_reproducibility(body: DemoIn) -> dict[str, Any]:
    """Invariant 1, before and after a fictional factor revision and a backdated
    correction. Runs on its own connection and is always rolled back."""
    with connect() as conn:
        try:
            return demo.run(conn, body.org_id, body.compliance_year)
        except EXPECTED as e:
            raise _fail(e) from e
        finally:
            conn.rollback()


class ProductionIn(BaseModel):
    facility_id: int
    product_code: str = Field(min_length=1)
    unit: str = "t"
    period_start: date
    period_end: date  # exclusive
    quantity: Decimal = Field(gt=0)
    document_id: int | None = None


@app.post("/api/production")
def create_production(body: ProductionIn, conn: Conn,
                      x_actor: Actor = "workbench") -> dict[str, Any]:
    """Output for a period: the denominator of emission intensity (GEI)."""
    try:
        pid = record_production(
            conn, facility_id=body.facility_id, product_code=body.product_code,
            unit=body.unit, period_start=body.period_start, period_end=body.period_end,
            quantity=body.quantity, document_id=body.document_id, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"production_id": pid}


class MeterIn(BaseModel):
    facility_id: int
    meter_code: str = Field(min_length=1)
    measures: str = "grid_electricity"
    uncertainty_pct: Decimal | None = Field(default=None, gt=0, le=100)
    calibration_document_id: int | None = None
    calibrated_on: date | None = None
    note: str | None = None


@app.post("/api/meters")
def create_meter(body: MeterIn, conn: Conn, x_actor: Actor = "workbench") -> dict[str, Any]:
    """Declare a meter, or re-declare it after recalibration. An uncertainty is
    accepted only with the stored calibration certificate that states it."""
    try:
        meter_id = declare_meter(
            conn, facility_id=body.facility_id, meter_code=body.meter_code,
            measures=body.measures, uncertainty_pct=body.uncertainty_pct,
            calibration_document_id=body.calibration_document_id,
            calibrated_on=body.calibrated_on, note=body.note, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"meter_id": meter_id}


@app.get("/api/meters")
def list_meters(org_id: int, conn: Conn) -> list[dict[str, Any]]:
    """Current meters for an organisation's facilities."""
    with conn.cursor(row_factory=dict_row) as cur:
        return plain(cur.execute(
            "SELECT m.meter_id, m.facility_id, f.name AS facility, m.meter_code, m.measures,"
            " m.uncertainty_pct, m.calibration_document_id, m.calibrated_on, m.supersedes"
            " FROM meter m JOIN facility f USING (facility_id)"
            " WHERE f.org_id = %s AND upper_inf(m.system_time_range)"
            " ORDER BY f.name, m.measures, m.meter_code", (org_id,)).fetchall())


class SampleIn(BaseModel):
    confidence: Decimal = Field(default=Decimal("0.95"), gt=0, lt=1)
    tolerable_pct: Decimal = Field(default=Decimal(5), gt=0, le=100)
    nonce: str = Field(default="1", max_length=40)


@app.post("/api/reports/{report_id}/sample")
def draw_sample(report_id: int, body: SampleIn, conn: Conn,
                x_actor: Actor = "workbench") -> dict[str, Any]:
    """Plan an audit sample of a stored report: lines picked in proportion to
    their tonnes, from a seed fixed by the report's hash. Drawing the same
    sample twice returns the first."""
    try:
        existing = conn.execute(
            "SELECT s.sample_id FROM audit_sample s JOIN report r USING (report_id)"
            " WHERE s.report_id = %s AND s.confidence = %s AND s.tolerable_pct = %s"
            " AND s.seed = r.output_sha256 || ':' || %s",
            (report_id, body.confidence, body.tolerable_pct, body.nonce)).fetchone()
        sample_id = existing[0] if existing else pps.draw(
            conn, report_id, confidence=body.confidence,
            tolerable_pct=body.tolerable_pct, nonce=body.nonce, actor=x_actor)
        return pps.summary(conn, sample_id)
    except EXPECTED as e:
        raise _fail(e) from e


@app.get("/api/reports/{report_id}/samples")
def list_samples(report_id: int, conn: Conn) -> list[dict[str, Any]]:
    with conn.cursor(row_factory=dict_row) as cur:
        return plain(cur.execute(
            "SELECT sample_id, confidence, tolerable_pct, planned_n, created_at"
            " FROM audit_sample WHERE report_id = %s ORDER BY sample_id",
            (report_id,)).fetchall())


@app.get("/api/samples/{sample_id}")
def get_sample(sample_id: int, conn: Conn) -> dict[str, Any]:
    try:
        return pps.summary(conn, sample_id)
    except EXPECTED as e:
        raise _fail(e) from e


class ResultIn(BaseModel):
    audited_tco2e: Decimal = Field(ge=0)
    finding: str = Field(min_length=1)


@app.post("/api/sample-items/{item_id}/result")
def sample_result(item_id: int, body: ResultIn, conn: Conn,
                  x_actor: Actor = "workbench") -> dict[str, Any]:
    """The figure the evidence supports for one selected line. Recorded once."""
    try:
        pps.record_result(conn, item_id, body.audited_tco2e, body.finding, x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"item_id": item_id, "recorded": True}


class EquivalenceIn(BaseModel):
    facility_id: int
    product_code: str = Field(min_length=1)
    compliance_year: str = "FY2025-26"
    factor: Decimal = Field(ge=0)
    equivalent_unit: str = "t"
    basis: str = Field(min_length=1)


@app.post("/api/equivalences")
def declare_equivalence(body: EquivalenceIn, conn: Conn,
                        x_actor: Actor = "workbench") -> dict[str, Any]:
    """Declare how a product converts into the equivalent product (BEE p. 8,
    clause 3.4(4)). Supersedes the current declaration, if any."""
    try:
        eid = set_equivalence(
            conn, facility_id=body.facility_id, product_code=body.product_code,
            fy=body.compliance_year, factor=body.factor,
            equivalent_unit=body.equivalent_unit, basis=body.basis, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"equivalence_id": eid}


@app.get("/api/equivalences")
def list_equivalences(org_id: int, conn: Conn) -> list[dict[str, Any]]:
    """Current declarations for an organisation's facilities."""
    with conn.cursor(row_factory=dict_row) as cur:
        return plain(cur.execute(
            "SELECT e.equivalence_id, f.name AS facility, e.product_code,"
            " lower(e.valid_time) AS fy_start, e.factor, e.equivalent_unit, e.basis,"
            " lower(e.system_time_range) AS declared_at, e.supersedes"
            " FROM product_equivalence e JOIN facility f USING (facility_id)"
            " WHERE f.org_id = %s AND upper_inf(e.system_time_range)"
            " ORDER BY f.name, lower(e.valid_time), e.product_code", (org_id,)).fetchall())


class TargetIn(BaseModel):
    facility_id: int
    compliance_year: str = "FY2025-26"
    value: Decimal = Field(ge=0)
    unit: str = Field(pattern=r"^tCO2e/.+")
    status: Literal["notified", "assumed"] = "assumed"
    source_citation: str = Field(min_length=1)
    source_url: str | None = None
    baseline_fy: str | None = None


@app.post("/api/targets")
def declare_target(body: TargetIn, conn: Conn, x_actor: Actor = "workbench") -> dict[str, Any]:
    """The notified GHG emission intensity target for a facility and year (BEE pp. 4, 22). A new
    one supersedes the current one. 'notified' means read in the notification itself."""
    try:
        tid = compliance.set_target(
            conn, facility_id=body.facility_id, fy=body.compliance_year, value=body.value,
            unit=body.unit, status=body.status, source_citation=body.source_citation,
            source_url=body.source_url, baseline_fy=body.baseline_fy, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"target_id": tid}


@app.get("/api/targets")
def list_targets(org_id: int, conn: Conn) -> list[dict[str, Any]]:
    """Current targets for an organisation's facilities."""
    with conn.cursor(row_factory=dict_row) as cur:
        return plain(cur.execute(
            "SELECT t.target_id, f.name AS facility, t.facility_id, lower(t.valid_time) AS fy_start,"
            " t.value, t.unit, t.status, t.source_citation, t.source_url, t.baseline_fy,"
            " lower(t.system_time_range) AS recorded_at, t.supersedes"
            " FROM intensity_target t JOIN facility f USING (facility_id)"
            " WHERE f.org_id = %s AND upper_inf(t.system_time_range)"
            " ORDER BY f.name, lower(t.valid_time)", (org_id,)).fetchall())


class BaselineIn(BaseModel):
    facility_id: int
    baseline_fy: str = "FY2023-24"
    intensity: Decimal = Field(ge=0)
    intensity_unit: str = Field(pattern=r"^tCO2e/.+")
    output: Decimal | None = Field(default=None, ge=0)
    output_unit: str | None = None
    status: Literal["notified", "assumed", "verified"] = "assumed"
    source_citation: str = Field(min_length=1)
    source_url: str | None = None


@app.post("/api/baselines")
def declare_baseline(body: BaselineIn, conn: Conn,
                     x_actor: Actor = "workbench") -> dict[str, Any]:
    """The baseline year's intensity for a facility. The BEE text never names the baseline year,
    so it is stated here and marked assumed unless read from a notification or verified data."""
    try:
        bid = set_baseline(
            conn, facility_id=body.facility_id, baseline_fy=body.baseline_fy,
            intensity=body.intensity, intensity_unit=body.intensity_unit, output=body.output,
            output_unit=body.output_unit, status=body.status,
            source_citation=body.source_citation, source_url=body.source_url, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"baseline_id": bid}


@app.get("/api/reports/{report_id}/entitlement")
def report_entitlement(report_id: int, conn: Conn) -> dict[str, Any]:
    """Entitlement under BEE's formula for a stored report, with targets and baselines read AS OF
    the report's own time. Decision support for a verifier: not Form B, not an assurance opinion."""
    try:
        return cast(dict[str, Any], json.loads(compliance.for_report(conn, report_id)))
    except LookupError as e:
        raise HTTPException(404, str(e)) from e


class BoundaryIn(BaseModel):
    activity_id: int
    boundary: Literal["inside", "outside"]
    basis: str = Field(min_length=1)


@app.post("/api/boundaries")
def declare_boundary(body: BoundaryIn, conn: Conn, x_actor: Actor = "workbench") -> dict[str, Any]:
    """Whether an activity lies inside the unit's gate-to-gate boundary, and why. Untagged activities
    are never assumed inside: a Form I draft counts them as incomplete."""
    try:
        tid = tag_activity(conn, activity_id=body.activity_id, boundary=body.boundary,
                           basis=body.basis, actor=x_actor)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"tag_id": tid}


@app.get("/api/reports/{report_id}/form-i")
def report_form_i(report_id: int, conn: Conn) -> dict[str, Any]:
    """A draft of BEE's Form I from a stored report, with boundary tags read AS OF the report's own
    time. A worksheet for the entity and its verifier: not a filing, not signed or certified."""
    try:
        return cast(dict[str, Any], json.loads(form_i_draft.for_report(conn, report_id)))
    except LookupError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/reports/{report_id}/form-a")
def report_form_a(report_id: int, conn: Conn) -> dict[str, Any]:
    """A draft of BEE's Form A from a stored report: the entitlement's own figures, laid out as the
    form asks. The entity's fields, signature and seal are left empty. Not a filing, not Form B."""
    try:
        return cast(dict[str, Any], json.loads(form_a_draft.for_report(conn, report_id)))
    except LookupError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/reports/{report_id}/verify")
def verify_report(report_id: int, conn: Conn) -> dict[str, Any]:
    """Regenerate a stored report AS OF its own time and compare byte for byte."""
    stored = conn.execute("SELECT output, output_sha256 FROM report WHERE report_id = %s",
                          (report_id,)).fetchone()
    if stored is None:
        raise HTTPException(404, f"no report {report_id}")
    try:
        again = regenerate(conn, report_id)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"report_id": report_id, "stored_sha256": stored[1],
            "regenerated_sha256": again.sha256,
            "byte_identical": again.output == stored[0]}


@app.post("/api/documents/{document_id}/extract")
def extract(document_id: int, conn: Conn, x_actor: Actor = "workbench") -> dict[str, Any]:
    """Read consumption_kwh from a stored document. The result is queued for a
    person to confirm; it is never used on the model's authority alone."""
    try:
        set_audit_context(conn, x_actor, None)
        return plain(review.extract_document(conn, document_id))
    except EXPECTED as e:
        raise _fail(e) from e
    except ImportError as e:  # scikit-learn missing or blocked on this machine
        raise HTTPException(503, f"the bill reader cannot load here: {e}") from e


@app.get("/api/review-queue")
def review_queue(conn: Conn) -> list[dict[str, Any]]:
    """Unconfirmed extractions, least confident first."""
    return plain(review.review_queue(conn))


@app.post("/api/extractions/{extraction_id}/confirm")
def confirm_extraction(extraction_id: int, conn: Conn,
                       x_actor: Actor = "workbench") -> dict[str, Any]:
    try:
        set_audit_context(conn, x_actor, "confirmed against the document")
        review.confirm(conn, extraction_id)
    except EXPECTED as e:
        raise _fail(e) from e
    return {"extraction_id": extraction_id, "human_verified": True}


@app.get("/api/exceptions")
def exception_log(org_id: int, conn: Conn) -> list[dict[str, Any]]:
    """Conditions a verifier should look at: missing evidence, hash mismatches,
    corrections after a report, a broken audit chain, unconfirmed extractions."""
    return plain(exceptions(conn, org_id))


@app.get("/api/calculations/{calculation_id}/attestation")
def factor_attestation(calculation_id: int, conn: Conn,
                       baseline_year: str | None = None) -> dict[str, Any]:
    """Which factor version a calculation used, and the figure under every
    other resolution policy as of the same moment."""
    try:
        return attestation(conn, calculation_id, baseline_year)
    except EXPECTED as e:
        raise _fail(e) from e


@app.get("/api/audit-chain")
def audit_chain(conn: Conn) -> dict[str, Any]:
    """The chain's latest hash, whether the chain is internally consistent, and
    whether it still matches the anchors kept outside the database."""
    broken = conn.execute("SELECT * FROM fn_verify_audit_chain()").fetchone()
    return anchor.check(conn) | {
        "intact": broken is None,
        "first_break": None if broken is None else {"event_id": broken[0],
                                                    "problem": broken[1]}}


@app.get("/api/coverage")
def audit_coverage(org_id: int, conn: Conn, policy: Policy | None = None) -> dict[str, Any]:
    """Share of currently reported tCO2e with a hashed source document, under
    one factor policy (figures under different policies are never added)."""
    return coverage(conn, org_id, policy.value if policy else None)


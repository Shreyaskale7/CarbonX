"""Monthly activity and production from a CSV, checked row by row before anything is written.

    python scripts/load_activity_csv.py data/templates/activity_template.csv --dry-run
    python scripts/load_activity_csv.py my_months.csv

Columns: kind (activity | production), facility_id, item (activity_type, e.g. grid_electricity, or product_code),
period_start, period_end (exclusive, YYYY-MM-DD), quantity, unit,
and for fuels ncv, ncv_unit (and optionally oxidation_factor); optional meter_id.

A period that crosses 31 March (a bill from 15 March to 15 April) is split at 1 April, by days, into one row per
financial year; the quantity is shared in proportion to the days (to 6 places, the last part takes the remainder so
the parts add up exactly), and the reason recorded in the audit log says so. This is done here, outside the
engine: the ledger itself still refuses a period that spans two financial years.

Rows go through the same record_activity / record_production as everything else, so the audit trigger,
bitemporal guard and unit checks apply. A file with any bad row writes nothing. No source document is
attached by this path: the rows are marked in the audit log with the actor and reason, and a verifier
will want the bill or meter log behind each. Real utility bills are never committed to the repo.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from itertools import pairwise
from pathlib import Path
from typing import Any

from carbonx.engine.calculate import activity_spec
from carbonx.units.core import parse_unit

HEADER = ["kind", "facility_id", "item", "period_start", "period_end", "quantity", "unit",
          "ncv", "ncv_unit", "oxidation_factor", "meter_id"]


def parse(text: str) -> list[dict[str, str]]:
    return [r for r in csv.DictReader(io.StringIO(text, newline="")) if any((v or "").strip() for v in r.values())]


def read(path: Path) -> list[dict[str, str]]:
    return parse(path.read_text(encoding="utf-8-sig"))


def _dec(s: str | None) -> Decimal | None:
    s = (s or "").strip()
    if not s:
        return None
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ValueError(f"{s!r} is not a number") from None
    if not d.is_finite():
        raise ValueError(f"{s!r} is not a finite number")
    return d


def problems(row: dict[str, str]) -> list[str]:
    """Why a row cannot be loaded (empty if it can). Pure."""
    out: list[str] = []

    def check(f: Any) -> None:
        try:
            f()
        except (ValueError, KeyError, TypeError) as e:
            out.append(str(e))

    kind = (row.get("kind") or "").strip()
    if kind not in ("activity", "production"):
        return ["kind must be 'activity' or 'production'"]
    check(lambda: int(row["facility_id"]))
    check(lambda: parse_unit((row.get("unit") or "").strip()))
    q: Decimal | None = None
    try:
        q = _dec(row.get("quantity"))
    except ValueError as e:
        out.append(str(e))
    if q is None:
        out.append("quantity is required")
    elif q < 0:
        out.append("quantity must be >= 0")
    try:
        a, b = date.fromisoformat(row["period_start"].strip()), date.fromisoformat(row["period_end"].strip())
        if b <= a:
            out.append("period_end must be after period_start (it is exclusive)")
    except (ValueError, KeyError, AttributeError):
        out.append("period_start and period_end must be dates, YYYY-MM-DD")
    item = (row.get("item") or "").strip()
    if kind == "activity":
        check(lambda: activity_spec(item))
        if not out:
            fuel = activity_spec(item).is_fuel
            has = (row.get("ncv") or "").strip() and (row.get("ncv_unit") or "").strip()
            if fuel and not has:
                out.append("a fuel needs ncv and ncv_unit")
            if not fuel and ((row.get("ncv") or "").strip() or (row.get("ncv_unit") or "").strip()):
                out.append(f"{item} takes no ncv")
            if has:
                check(lambda: parse_unit(row["ncv_unit"].strip()))
                try:
                    n = _dec(row["ncv"])
                    if n is None or n <= 0:
                        out.append("ncv must be > 0")
                except ValueError as e:
                    out.append(str(e))
    elif not item:
        out.append("item (product_code) is required for production")
    return out


def _april_firsts(a: date, b: date) -> list[date]:
    """The 1 Aprils strictly inside (a, b): where a period must be cut."""
    return [date(y, 4, 1) for y in range(a.year, b.year + 1) if a < date(y, 4, 1) < b]


def split_at_fy(row: dict[str, str]) -> list[tuple[dict[str, str], str | None]]:
    """One valid row -> (row, note) per financial year it touches. A row inside one financial year comes back
    unchanged with note None. Quantity is shared by days, rounded to 6 places; the last part takes the
    remainder, so the parts add up to the original exactly."""
    a, b = date.fromisoformat(row["period_start"].strip()), date.fromisoformat(row["period_end"].strip())
    cuts = _april_firsts(a, b)
    if not cuts:
        return [(row, None)]
    edges = [a, *cuts, b]
    total, q = (b - a).days, Decimal(row["quantity"].strip())
    out, used = [], Decimal(0)
    for k, (s, e) in enumerate(pairwise(edges)):
        days = (e - s).days
        part = q - used if k == len(edges) - 2 else (q * days / total).quantize(Decimal("0.000001"), ROUND_HALF_EVEN)
        used += part
        out.append(({**row, "period_start": s.isoformat(), "period_end": e.isoformat(), "quantity": format(part, "f")},
                    f"split at 1 April by days: {days} of {total} days of {a}..{b}"))
    return out


def load(conn: Any, rows: list[dict[str, str]], *, actor: str, reason: str) -> list[int]:
    """Write every row in one transaction; ids in file order. Raises before writing if any row is bad."""
    from carbonx.engine.calculate import record_activity
    from carbonx.engine.production import record_production
    bad = {i: p for i, r in enumerate(rows, start=2) if (p := problems(r))}
    if bad:
        raise ValueError("; ".join(f"line {i}: {', '.join(p)}" for i, p in bad.items()))
    ids = []
    with conn.transaction():
        for r, note in [part for row in rows for part in split_at_fy(row)]:
            common: dict[str, Any] = {
                "facility_id": int(r["facility_id"]), "period_start": date.fromisoformat(r["period_start"].strip()),
                "period_end": date.fromisoformat(r["period_end"].strip()), "quantity": Decimal(r["quantity"].strip()),
                "unit": r["unit"].strip(), "actor": actor, "reason": f"{reason}; {note}" if note else reason}
            if r["kind"].strip() == "production":
                ids.append(record_production(conn, product_code=r["item"].strip(), **common))
                continue
            ox = _dec(r.get("oxidation_factor"))
            ids.append(record_activity(
                conn, activity_type=r["item"].strip(), ncv=_dec(r.get("ncv")),
                ncv_unit=(r.get("ncv_unit") or "").strip() or None, oxidation_factor=ox if ox is not None else Decimal(1),
                meter_id=int(r["meter_id"]) if (r.get("meter_id") or "").strip() else None, **common))
    return ids

"""Database paths of the evidence pack and the CSV import. Rolled back; skipped when Postgres is down."""
from decimal import Decimal

import pytest
from test_entitlement import FY, _target, plant  # noqa: F401  (plant is a fixture)

from carbonx.compliance import boundary, evidence_pack
from carbonx.compliance import entitlement as ent
from carbonx.engine.report import generate_report
from carbonx.factors.registry import Policy
from carbonx.ingest import activity_csv


def csv_row(facility_id, **kw):
    base = {"kind": "activity", "facility_id": str(facility_id), "item": "grid_electricity",
            "period_start": "2025-05-01", "period_end": "2025-06-01", "quantity": "100000",
            "unit": "kWh", "ncv": "", "ncv_unit": "", "oxidation_factor": "", "meter_id": ""}
    return base | kw


def test_a_stored_report_gives_a_pack_that_verifies_and_is_stable(conn, plant):  # noqa: F811
    org_id, facility_id, activity_id = plant
    _target(conn, facility_id, "9")
    boundary.tag_activity(conn, activity_id=activity_id, boundary="inside", basis="main meter")
    report = generate_report(conn, org_id, FY, Policy.VINTAGE_MATCHED)
    files = evidence_pack.for_report(conn, report.report_id)
    assert evidence_pack.verify(files) == []
    assert evidence_pack.recompute(files) == []
    assert files["report.json"] == report.output.encode("utf-8")
    assert files["entitlement.json"] == ent.for_report(conn, report.report_id).encode("utf-8")
    _target(conn, facility_id, "12")                       # a later target must not change the pack
    assert evidence_pack.to_zip(evidence_pack.for_report(conn, report.report_id)) == evidence_pack.to_zip(files)


def test_no_pack_for_a_report_that_does_not_exist(conn):
    with pytest.raises(LookupError):
        evidence_pack.for_report(conn, -1)


def test_csv_rows_are_stored_and_audited(conn, plant):  # noqa: F811
    _, facility_id, _ = plant
    rows = [csv_row(facility_id),
            csv_row(facility_id, kind="production", item="al", quantity="7.5", unit="t")]
    activity_id, production_id = activity_csv.load(conn, rows, actor="csv-test", reason="May figures")
    assert conn.execute("SELECT quantity, unit FROM activity WHERE activity_id = %s",
                        (activity_id,)).fetchone() == (Decimal(100000), "kWh")
    assert conn.execute("SELECT quantity FROM production_record WHERE production_id = %s",
                        (production_id,)).fetchone() == (Decimal("7.5"),)
    assert conn.execute("SELECT actor, reason FROM audit_event WHERE entity_table = 'activity'"
                        " AND entity_id = %s", (activity_id,)).fetchone() == ("csv-test", "May figures")


def test_one_bad_row_writes_nothing(conn, plant):  # noqa: F811
    _, facility_id, _ = plant
    count = "SELECT count(*) FROM activity WHERE facility_id = %s"
    before = conn.execute(count, (facility_id,)).fetchone()
    with pytest.raises(ValueError, match="line 3"):
        activity_csv.load(conn, [csv_row(facility_id), csv_row(facility_id, quantity="-1")],
                          actor="csv-test", reason="r")
    # a row only the database can refuse (no such meter) rolls the earlier ones back too
    with pytest.raises(LookupError):
        activity_csv.load(conn, [csv_row(facility_id), csv_row(facility_id, meter_id="999999999")],
                          actor="csv-test", reason="r")
    assert conn.execute(count, (facility_id,)).fetchone() == before

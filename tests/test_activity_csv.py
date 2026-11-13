"""CSV import: row validation is pure, so it is tested without a database."""
from pathlib import Path

from carbonx.ingest.activity_csv import HEADER, problems, read

ROOT = Path(__file__).resolve().parents[1]


def row(**kw):
    base = {"kind": "activity", "facility_id": "1", "item": "grid_electricity", "period_start": "2025-04-01",
                "period_end": "2025-05-01", "quantity": "120000", "unit": "kWh", "ncv": "", "ncv_unit": "",
                "oxidation_factor": "", "meter_id": ""}
    base.update(kw)
    return base


def test_template_rows_are_valid_and_header_matches():
    rows = read(ROOT / "data/templates/activity_template.csv")
    assert list(rows[0]) == HEADER
    assert [problems(r) for r in rows] == [[], [], []]


def test_refusals():
    assert problems(row(quantity="-1"))
    assert problems(row(quantity="abc"))
    assert problems(row(quantity="NaN"))
    assert problems(row(unit="furlongs"))
    assert problems(row(item="fuel.other_bituminous_coal"))              # fuel without ncv
    assert problems(row(ncv="4000", ncv_unit="kcal/kg"))                 # electricity takes no ncv
    assert problems(row(item="steam"))                                   # unknown activity type
    assert problems(row(period_start="2025-03-15", period_end="2025-04-15"))   # crosses a financial year
    assert problems(row(period_end="2025-04-01"))
    assert problems(row(kind="other"))
    assert problems(row(kind="production", item=""))

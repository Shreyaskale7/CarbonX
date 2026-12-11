"""CSV import: row validation is pure, so it is tested without a database."""
from datetime import date
from decimal import Decimal
from pathlib import Path

from carbonx.engine.calculate import fy_of
from carbonx.ingest.activity_csv import HEADER, problems, read, split_at_fy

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
    assert problems(row(period_end="2025-04-01"))
    assert problems(row(kind="other"))
    assert problems(row(kind="production", item=""))


def test_a_period_inside_one_year_is_not_split():
    assert split_at_fy(row()) == [(row(), None)]
    assert len(split_at_fy(row(period_start="2025-03-01", period_end="2025-04-01"))) == 1      # ends on 31 March


def test_a_bill_across_31_march_is_split_by_days_and_adds_up():
    r = row(period_start="2025-03-15", period_end="2025-04-15", quantity="31000")
    assert problems(r) == []
    (a, na), (b, nb) = split_at_fy(r)
    assert (a["period_start"], a["period_end"], b["period_start"], b["period_end"]) == \
        ("2025-03-15", "2025-04-01", "2025-04-01", "2025-04-15")
    assert (Decimal(a["quantity"]), Decimal(b["quantity"])) == (Decimal(17000), Decimal(14000))   # 17 and 14 of 31 days
    assert "17 of 31 days" in na and "14 of 31 days" in nb
    assert fy_of(date.fromisoformat(a["period_start"])) == "FY2024-25" and fy_of(date.fromisoformat(b["period_start"])) == "FY2025-26"


def test_the_parts_always_add_up_exactly_even_when_the_share_does_not_divide():
    for q in ("100000", "1", "0.000001", "7.123457", "99999.999999"):
        parts = split_at_fy(row(period_start="2025-03-10", period_end="2025-04-20", quantity=q))
        assert sum(Decimal(p["quantity"]) for p, _ in parts) == Decimal(q)
        assert all(Decimal(p["quantity"]) >= 0 for p, _ in parts)


def test_a_period_spanning_three_april_firsts_is_split_in_four():
    parts = split_at_fy(row(period_start="2024-03-01", period_end="2026-04-10", quantity="1000"))
    assert [(p["period_start"], p["period_end"]) for p, _ in parts] == [
        ("2024-03-01", "2024-04-01"), ("2024-04-01", "2025-04-01"), ("2025-04-01", "2026-04-01"), ("2026-04-01", "2026-04-10")]

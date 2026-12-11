"""Unit-aware candidates, noisy-text cleanup, OCR rows and honest confidence. No database.

The HT fixture below is written from scratch to have the shape of an Indian HT bill charged on kVAh (a meter
table with KWH, KVAH and RKVAH rows, and "Billed Units (kVAh)" in the charges). It is not a copy of any utility's
bill. On it, the extractor on main picked the kVAh figure at about 0.9 confidence."""
import random

import pytest

from carbonx.extraction.extract import CONFIDENCE_CAP, ConsumptionModel, candidates
from carbonx.extraction.synthetic import (
    EXTRA,
    SEEN,
    TRAIN,
    corpus,
    double_text,
    make_bill,
)
from carbonx.extraction.tokens import text_from_boxes, undouble, unit_of

HT = """SYNTHETIC HT BILL FORMAT (TEST FIXTURE, NOT A REAL BILL)
Consumer No 000000000000 Billing Month NOV-2026
Contract Demand 280 kVA Sanctioned Load 450 kW
Meter No HT0001 MF 100.00
Parameter Current Reading Previous Reading Difference MF Consumption
KWH 12,345.678 12,028.321 317.357 100 31,735.7
KVAH 13,120.501 12,730.263 390.238 100 39,023.8
RKVAH 4,120.000 4,000.000 120.000 100 12,000.0
MD (KVA) 215.4
Billed Units (kVAh) 39,023.8
Energy Charges (Rs) 4,13,652.28
Power Factor 0.813
Net Amount Payable Rs. 5,02,114.00"""

KVAH_ONLY = """SYNTHETIC BILL (TEST FIXTURE, NOT A REAL BILL)
Billing Month NOV-2026
Billed Units (kVAh) 39,023.8
Energy Charges (Rs) 4,13,652.28"""


def unit_by_value(text: str) -> dict[float, set]:
    out: dict[float, set] = {}
    for c in candidates(text):
        out.setdefault(c.value, set()).add(c.unit)
    return out


# ---- units ---------------------------------------------------------------------------

@pytest.mark.parametrize(("token", "unit"), [
    ("kWh", "kwh"), ("(kWh)", "kwh"), ("KWH", "kwh"), ("kVAh", "kvah"), ("(kVAh)", "kvah"), ("RKVAH", "rkvah"),
    ("kVArh", "rkvah"), ("kVA", "kva"), ("(KVA)", "kva"), ("kW", "kw"), ("Rs.", "currency"), ("₹", "currency"),
    ("$", "currency"), ("Units", "units"), ("kWh/kVAh", None), ("Reading", None),
])
def test_unit_of(token, unit):
    assert unit_of(token) == unit


def test_every_number_in_the_ht_fixture_carries_its_own_unit():
    units = unit_by_value(HT)
    assert units[31735.7] == {"kwh"}                    # KWH row
    assert units[39023.8] == {"kvah"}                   # KVAH row and "Billed Units (kVAh)"
    assert units[12000.0] == {"rkvah"}
    assert units[280.0] == {"kva"} and units[450.0] == {"kw"} and units[215.4] == {"kva"}
    assert units[413652.28] == {"currency"} and units[502114.0] == {"currency"}


def test_inline_units_and_currency_prefixes():
    units = unit_by_value("Total kWh 1,967\nTotal kVAh 2,100\nOn-peak 557 kWh x $0.13414 $74.72\nAmount ₹9,500")
    assert units[1967.0] == {"kwh"} and units[2100.0] == {"kvah"} and units[557.0] == {"kwh"}
    assert units[0.13414] == {"currency"} and units[74.72] == {"currency"} and units[9500.0] == {"currency"}


def test_a_unit_word_over_a_row_of_numbers_goes_only_to_its_own_column():
    """'KWH KVAH RKVAH' over three numbers used to give all three the 'kwh' cue."""
    by = {c.value: c for c in candidates("KWH KVAH RKVAH\n31735.7 39023.8 12000.0")}
    assert (by[31735.7].unit, by[39023.8].unit, by[12000.0].unit) == ("kwh", "kvah", "rkvah")
    assert "A=kwh" in by[31735.7].features and "A=kwh" not in by[39023.8].features


# ---- the model ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def model():
    bills = corpus(60, SEEN, seed=3)
    m = ConsumptionModel()
    m.fit_leave_one_layout_out([b.text for b in bills], [b.kwh for b in bills], [b.layout for b in bills])
    return m


def test_the_kvah_figure_loses_to_the_kwh_row_on_the_ht_fixture(model):
    """The miss on the public HT sample: the kVAh total (39,023.8) won. Trained only on layouts 1-5, the model
    must not pick it, and whatever it picks must come from the KWH row. Picking the right cell of that row is
    left to training layouts that have such a table (12); with 1-5 alone it may not."""
    e = model.predict(HT)
    assert e.value != 39023.8
    assert e.value in {c.value for c in candidates(HT) if c.unit == "kwh"}
    assert all(c["value"] != 39023.8 for c in model.top_candidates(HT, 1))


def test_with_the_ht_layout_in_training_the_kwh_consumption_is_found():
    bills = corpus(40, TRAIN, seed=11)
    m = ConsumptionModel()
    m.fit_leave_one_layout_out([b.text for b in bills], [b.kwh for b in bills], [b.layout for b in bills])
    assert m.predict(HT).value == 31735.7


def test_a_bill_that_prints_only_kvah_still_answers_but_goes_to_review(model):
    """kVAh is a strong penalty, not a rule: a bill with no kWh cell still returns its best number, with capped
    confidence and a reason, instead of nothing."""
    e = model.predict(KVAH_ONLY)
    assert e.value is not None
    assert e.needs_review and e.confidence <= CONFIDENCE_CAP
    assert any("unit" in r for r in e.reasons)


def test_close_or_unitless_winners_are_capped_and_flagged(model):
    for b in corpus(20, SEEN + EXTRA, seed=12):
        e = model.predict(b.text)
        if e.needs_review:
            assert e.confidence <= CONFIDENCE_CAP and e.reasons
        else:
            assert not e.reasons


def test_a_value_printed_twice_is_one_answer(model):
    """A total in a summary and again in the details must not split its probability between two candidates."""
    once = "Usage this period\nTotal kWh 1,967\nOn-peak 557 kWh\nOff-peak 1,410 kWh"
    twice = "Your energy use: 1,967 kWh\n" + once
    vals = [c["value"] for c in model.top_candidates(twice, 3)]
    assert len(vals) == len(set(vals))


def test_review_mode_lists_three_values_with_their_lines(model):
    top = model.top_candidates(HT, 3)
    assert len(top) == 3
    assert all(set(c) == {"value", "probability", "unit", "context"} and c["context"] for c in top)
    assert sum(c["probability"] for c in top) <= 1.0 + 1e-6


# ---- doubled text layers ---------------------------------------------------------------------

def test_undouble_collapses_a_doubled_line_and_leaves_ordinary_lines_alone():
    assert undouble("TToottaall kkWWhh 11,,996677") == "Total kWh 1,967"
    assert undouble("Meter 1100 Multiplier 100 Mill Road 22") == "Meter 1100 Multiplier 100 Mill Road 22"
    assert undouble("Billed Units 4400") == "Billed Units 4400"


@pytest.mark.parametrize("layout", TRAIN)
def test_the_true_value_survives_a_doubled_text_layer(layout):
    rng = random.Random(layout)
    for _ in range(20):
        b = make_bill(rng, layout)
        assert any(c.value == b.kwh for c in candidates(double_text(b.text, rng, share=1.0))), b.text


@pytest.mark.parametrize("layout", EXTRA)
def test_the_true_value_is_a_candidate_on_the_new_layouts(layout):
    rng = random.Random(layout)
    for _ in range(50):
        b = make_bill(rng, layout)
        assert any(c.value == b.kwh for c in candidates(b.text)), b.text


# ---- OCR boxes ---------------------------------------------------------------------------

def _box(text, x0, y0, w=None, h=10):
    return {"text": text, "x0": x0, "x1": x0 + (w or 7 * len(text)), "y0": y0, "y1": y0 + h}


def test_ocr_boxes_become_aligned_rows_that_pair_with_their_header():
    """A meter table whose header has no cell over the row labels: every row must still come out with the same
    number of cells, so each number pairs with the header cell above it."""
    boxes = [
        _box("Present", 100, 0), _box("Last", 200, 0), _box("MF", 300, 0), _box("kWh", 400, 0),
        _box("KWH", 10, 20), _box("3228.82", 100, 20), _box("2951.95", 200, 20), _box("100", 300, 20),
        _box("27687.0", 400, 21),
        _box("KVAH", 10, 40), _box("3400.10", 100, 40), _box("3100.00", 200, 39), _box("100", 300, 40),
    ]
    lines = text_from_boxes(boxes).splitlines()
    assert lines == ["-  Present  Last  MF  kWh", "KWH  3228.82  2951.95  100  27687.0",
                     "KVAH  3400.10  3100.00  100  -"]
    by = {c.value: c for c in candidates("\n".join(lines))}
    assert by[27687.0].features.get("H=kwh") == 1.0
    assert "H=kwh" not in by[3228.82].features


def test_words_close_together_stay_one_cell():
    boxes = [_box("Units", 10, 0, 35), _box("Consumed", 48, 0, 56), _box("1234", 200, 0)]
    assert text_from_boxes(boxes) == "Units Consumed  1234"


def test_an_account_number_is_never_the_consumption(model):
    text = "Account No 123456789012345\nUnits consumed 4,200 kWh\nTotal 4,200 kWh"

    assert model.predict(text).value == 4200.0
    assert all(c["value"] < 1e11 for c in model.top_candidates(text, 3)[:1])


def test_two_plausible_kwh_figures_that_disagree_go_to_review(model):
    text = "Figure A  100 kWh\nFigure B  4,200 kWh"
    p = model.predict(text)
    assert p.needs_review and p.confidence <= 0.5

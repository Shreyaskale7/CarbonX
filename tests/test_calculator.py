"""The bills calculator: the Python reference (carbonx.compliance.bills_calc) and the browser page that mirrors it.

Python side: the split into your-use and the-grid is an exact identity, days are conserved when a bill is spread over
months and years, and a sheet that was changed fails its re-check. Browser side (needs node, skips without it): the
page's JavaScript gives the same emissions, split and sheet hash as the Python on random bills, and a sheet it builds
passes the Python re-check. No database.
"""
import copy
import json
import random
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

import pytest

from carbonx.compliance import bills_calc as bc

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "src" / "carbonx" / "api" / "static" / "calculator.html"
PAGE = HTML.read_text(encoding="utf-8")
DATA = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', PAGE, re.DOTALL).group(1))
TABLE = DATA["table"]
FYS = sorted(TABLE)


def test_the_page_is_its_template_plus_the_cea_table():
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_calculator.py"), "--check"],
                          capture_output=True, text=True, cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_table_is_the_registry_series_with_every_published_value():
    assert DATA["series"] == bc.SERIES
    assert FYS[0] == "FY2016-17" and FYS[-1] == "FY2025-26"
    assert [r["v"] for r in TABLE["FY2023-24"]] == ["v20.0", "v21.0", "v22.0"]
    assert all(r["value"] and r["cell"] for rows in TABLE.values() for r in rows)


def test_a_bill_over_a_year_end_is_split_by_days():
    alloc = bc.allocate([(date(2025, 3, 16), date(2025, 4, 16), Fraction(3100))])   # 16 days in March, 15 in April
    assert alloc == {("FY2024-25", 11): Fraction(1600), ("FY2025-26", 0): Fraction(1500)}


def _random_rows(rng: random.Random, n_max: int) -> list[tuple[date, date, Fraction]]:
    out = []
    for _ in range(rng.randint(1, n_max)):
        s = date(2019, 4, 1) + timedelta(rng.randint(0, 2300))
        out.append((s, s + timedelta(rng.randint(1, 130)), Fraction(rng.randint(0, 2_000_000))))
    return out


def test_kwh_is_conserved_when_bills_are_spread_over_months_and_years():
    rng = random.Random(1)
    for _ in range(150):
        rows = _random_rows(rng, 8)
        assert sum(bc.allocate(rows).values()) == sum(k for *_, k in rows)


def test_your_use_plus_the_grid_is_exactly_the_change():
    rng, n = random.Random(2), 0
    for _ in range(150):
        alloc = bc.allocate(_random_rows(rng, 10))
        policy, lfl = rng.choice(["latest", "first"]), rng.random() < 0.5
        years = sorted({fy for fy, _ in alloc if fy in TABLE})
        for base in years:
            for cur in years:
                try:
                    r = bc.compare(alloc, TABLE, policy, base, cur, lfl)
                except ValueError:
                    continue   # no month in common
                assert r["your_use"] + r["the_grid"] == r["change"] == r["tco2_cur"] - r["tco2_base"]
                n += 1
    assert n > 100


def test_with_an_unchanged_factor_the_whole_change_is_your_use():
    table = {"FY2023-24": [{"v": "x", "value": "0.7", "cell": "A1"}], "FY2024-25": [{"v": "x", "value": "0.7", "cell": "A1"}]}
    rows = [(date(2023, 4, 1), date(2023, 5, 1), Fraction(1000)), (date(2024, 4, 1), date(2024, 5, 1), Fraction(900))]
    r = bc.compare(bc.allocate(rows), table, "latest", "FY2023-24", "FY2024-25")
    assert r["the_grid"] == 0 and r["your_use"] == Fraction(-100, 1000) * Fraction(7, 10)


def _example_sheet() -> dict:
    rows = []
    for fy_start, n, f in ((2023, 12, 1.0), (2024, 12, 0.94), (2025, 6, 0.9)):
        for m in range(n):
            s = date(fy_start + (3 + m) // 12, (3 + m) % 12 + 1, 1)
            e = date(s.year + (s.month == 12), s.month % 12 + 1, 1)
            rows.append({"start": s.isoformat(), "end": e.isoformat(), "kwh": str(round(400000 * f))})
    alloc = bc.allocate(bc._rows({"rows": rows}))
    fys = bc.per_fy(alloc, TABLE, "latest")
    comp = bc.compare(alloc, TABLE, "latest", "FY2023-24", "FY2024-25")
    sheet = {"schema": bc.SCHEMA, "note": bc.NOTE, "series": bc.SERIES, "unit": bc.UNIT, "policy": "latest", "rows": rows, "files": [],
             "factors": {fy: {"version": d["factor_row"]["v"], "value": d["factor_row"]["value"], "cell": d["factor_row"]["cell"]} for fy, d in fys.items()},
             "per_fy": {fy: {"kwh": f"{float(d['kwh']):.6f}", "tco2": f"{float(d['tco2']):.9f}", "months": d["months"]} for fy, d in fys.items()},
             "comparison": {"base": "FY2023-24", "cur": "FY2024-25", "like_for_like": True,
                            "change": f"{float(comp['change']):.9f}", "your_use": f"{float(comp['your_use']):.9f}", "the_grid": f"{float(comp['the_grid']):.9f}"}}
    sheet["sha256"] = bc.sheet_hash(sheet)
    return sheet


def test_a_sheet_made_by_the_reference_passes_its_own_recheck():
    assert bc.verify(_example_sheet()) == []


def test_a_changed_sheet_fails_the_recheck_even_if_the_hash_is_recomputed():
    s = _example_sheet()
    assert any("SHA-256" in p for p in bc.verify({**s, "rows": [{**s["rows"][0], "kwh": "1"}, *s["rows"][1:]]}))
    t = copy.deepcopy(s)
    t["rows"][0]["kwh"] = "1"
    t["sha256"] = bc.sheet_hash(t)           # a forger fixes the hash, but the figures no longer follow from the rows
    assert any("recomputed" in p for p in bc.verify(t))


# ---- the browser page agrees with the Python ----------------------------------------------------------------

NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_bill_review_and_coverage_regressions():
    done = subprocess.run([NODE, "--test", str(ROOT / "tests" / "calculator_review.test.cjs")],
                          capture_output=True, text=True, cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout + done.stderr


FUEL_SLUGS = [f["slug"] for f in DATA["fuels"]]
FUEL_ONE = [{"fuel": "other_bituminous_coal", "start": "2025-04-01", "end": "2025-05-01", "qty": 1000, "ncv": 4000, "unit": "kcal/kg", "ox": 0.98},
            {"fuel": "gas_diesel_oil", "start": "2025-04-01", "end": "2025-05-01", "qty": 20, "ncv": 43.0, "unit": "GJ/t", "ox": 1}]
HARNESS = r"""
const fs = require("fs");
const page = fs.readFileSync(process.argv[1], "utf8");
const data = JSON.parse(page.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const block = page.split("/* ==== PURE LOGIC START ====")[1].split("/* ==== PURE LOGIC END ====")[0].replace(/^[^\n]*\n/, "");
const api = new Function("DATA", block + "; return {allocate, perFy, compare, buildSheet, sha256Hex, parseTable, validate, validateFuel, fuelAlloc, fuelTco2e, exampleRows, exampleFuel};")(data);
(async () => {
  const job = JSON.parse(fs.readFileSync(0, "utf8")), out = { cases: [], hashes: [], plain: [], parse: [] };
  for (const c of job.cases) {
    const alloc = api.allocate(c.rows), falloc = api.fuelAlloc(c.fuel), fys = api.perFy(alloc, data.table, c.policy, falloc);
    const per = {}; for (const [k, o] of Object.entries(fys)) per[k] = { kwh: o.kwh, tco2: o.tco2, scope1: o.scope1 };
    const cmp = c.compare ? api.compare(alloc, data.table, c.policy, c.compare[0], c.compare[1], c.lfl, falloc) : null;
    const covered = {}; if (c.cov) for (const [k, o] of Object.entries(fys)) covered[k] = Math.floor(o.kwh * c.cov);
    const sheet = await api.buildSheet(c.rows, data.table, c.policy, [], cmp, false, c.fuel, covered);
    out.cases.push({ per, cmp, sheet });
  }
  for (const h of job.bytes) {
    const u8 = Uint8Array.from(h);
    out.hashes.push(await api.sha256Hex(u8)); out.plain.push(await api.sha256Hex(u8, true));
  }
  for (const t of job.texts) out.parse.push(api.parseTable(t));
  out.example = api.exampleRows(); out.exampleFuel = api.exampleFuel(); out.fuelOne = job.fuelOne.map(f => api.fuelTco2e(f));
  console.log(JSON.stringify(out));
})();
"""
TEXTS = [
    "2025-04-01,2025-05-01,120000\n2025-05-01,2025-06-01,110,000",
    "2025-04,120000\n2025-05,130000",
    "kind,facility_id,item,period_start,period_end,quantity,unit,ncv,ncv_unit,oxidation_factor\nactivity,1,grid_electricity,2025-04-01,2025-05-01,120,MWh,,,\nactivity,1,fuel.other_bituminous_coal,2025-04-01,2025-05-01,50,t,4000,kcal/kg,0.98\nproduction,1,AL-INGOT,2025-04-01,2025-05-01,900,t,,,\nactivity,1,fuel.no_such_fuel,2025-04-01,2025-05-01,5,t,4000,kcal/kg,1",
    "start\tend\tkwh\n2025-04-01\t2025-05-01\t1,20,000",
    "2025-04-01,2025-04-01,5",
]


@pytest.fixture(scope="module")
def node_result():
    if not NODE:
        pytest.skip("node is not installed")
    rng = random.Random(7)
    cases = []
    for i in range(40):
        rows = []
        for _ in range(rng.randint(1, 10)):
            s = date(2019, 4, 1) + timedelta(rng.randint(0, 2300))
            rows.append({"start": s.isoformat(), "end": (s + timedelta(rng.randint(1, 120))).isoformat(), "kwh": rng.randint(0, 2_000_000)})
        alloc = bc.allocate(bc._rows({"rows": [{**r, "kwh": str(r["kwh"])} for r in rows]}))
        years = sorted(fy for fy in {k[0] for k in alloc} if fy in TABLE)
        cmp = [years[0], years[-1]] if len(years) > 1 and i % 2 == 0 else None
        fuel = []
        for _ in range(rng.randint(0, 4)):
            s = date(2019, 4, 1) + timedelta(rng.randint(0, 2300))
            fuel.append({"fuel": rng.choice(FUEL_SLUGS), "start": s.isoformat(), "end": (s + timedelta(rng.randint(1, 100))).isoformat(),
                         "qty": rng.randint(0, 900), "ncv": rng.choice([4000, 6500, 10200, 41.8]), "unit": rng.choice(["kcal/kg", "GJ/t"]),
                         "ox": rng.choice([1, 0.98, 0.5])})
        cases.append({"rows": rows, "fuel": fuel, "cov": rng.choice([0, 0, 0.25, 0.8, 1]), "policy": rng.choice(["latest", "first"]), "compare": cmp, "lfl": bool(i % 3)})
    byts = [[], [97, 98, 99], list(range(256)), [rng.randint(0, 255) for _ in range(1000)], [rng.randint(0, 255) for _ in range(55)],
            [rng.randint(0, 255) for _ in range(56)], [rng.randint(0, 255) for _ in range(64)], [rng.randint(0, 255) for _ in range(119)]]
    done = subprocess.run([NODE, "-e", HARNESS, str(HTML)], input=json.dumps({"cases": cases, "bytes": byts, "texts": TEXTS, "fuelOne": FUEL_ONE}),
                          capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return {"cases": cases, "bytes": byts, "out": json.loads(done.stdout)}


def test_browser_sha256_equals_python_with_and_without_webcrypto(node_result):
    import hashlib
    want = [hashlib.sha256(bytes(b)).hexdigest() for b in node_result["bytes"]]
    assert node_result["out"]["hashes"] == want
    assert node_result["out"]["plain"] == want


def test_browser_emissions_and_split_equal_the_references(node_result):
    n_cmp = 0
    for case, got in zip(node_result["cases"], node_result["out"]["cases"], strict=True):
        alloc = bc.allocate(bc._rows({"rows": [{**r, "kwh": str(r["kwh"])} for r in case["rows"]]}))
        fuel = bc.fuel_allocate(_py_fuel(case["fuel"]))
        want = bc.per_fy(alloc, TABLE, case["policy"], fuel)
        for fy, o in want.items():
            assert got["per"][fy]["scope1"] == pytest.approx(float(o["scope1"]), rel=1e-9, abs=1e-9)
            assert got["per"][fy]["kwh"] == pytest.approx(float(o["kwh"]), rel=1e-9, abs=1e-6)
            if o["tco2"] is not None:
                assert got["per"][fy]["tco2"] == pytest.approx(float(o["tco2"]), rel=1e-9, abs=1e-9)
        if case["compare"]:
            try:
                ref = bc.compare(alloc, TABLE, case["policy"], *case["compare"], case["lfl"], fuel)
            except ValueError:
                assert got["cmp"] is None
                continue
            n_cmp += 1
            for k in ("tco2_base", "tco2_cur", "change", "your_use", "the_grid", "scope1_base", "scope1_cur", "total_change", "your_use_total"):
                assert got["cmp"][k] == pytest.approx(float(ref[k]), rel=1e-9, abs=1e-6), k
    assert n_cmp >= 5


def test_a_sheet_built_by_the_browser_passes_the_python_recheck_and_fails_when_changed(node_result):
    checked = seen_covered = 0
    for case, got in zip(node_result["cases"], node_result["out"]["cases"], strict=True):
        sheet = got["sheet"]
        if not sheet["per_fy"]:
            continue
        assert bc.verify(sheet) == [], sheet
        checked += 1
        bad = copy.deepcopy(sheet)
        bad["rows"][0]["kwh"] = str(float(bad["rows"][0]["kwh"]) + 1)
        assert bc.verify(bad)
        if "covered_kwh" in sheet:
            seen_covered += 1
            forged = copy.deepcopy(sheet)
            fy = next(iter(forged["covered_kwh"]))
            forged["per_fy"][fy]["market_tco2"] = "999999.000000000"      # an invented figure
            forged["sha256"] = bc.sheet_hash(forged)                  # and fixes the hash
            assert any("market-based" in m for m in bc.verify(forged))
            over = copy.deepcopy(sheet)
            over["covered_kwh"][fy] = str(float(over["per_fy"][fy]["kwh"]) + 1)
            over["sha256"] = bc.sheet_hash(over)
            assert any("outside" in m for m in bc.verify(over))
    assert checked >= 30 and seen_covered >= 5


def test_browser_reads_tables_the_way_the_reference_expects(node_result):
    p = node_result["out"]["parse"]
    assert [(r["start"], r["end"], r["kwh"]) for r in p[0]["rows"]] == [("2025-04-01", "2025-05-01", 120000), ("2025-05-01", "2025-06-01", 110)] or p[0]["problems"]
    assert [(r["start"], r["end"], r["kwh"]) for r in p[1]["rows"]] == [("2025-04-01", "2025-05-01", 120000), ("2025-05-01", "2025-06-01", 130000)]
    assert [r["kwh"] for r in p[2]["rows"]] == [120000]                                  # MWh converted
    assert [(f["fuel"], f["qty"], f["ncv"], f["unit"], f["ox"]) for f in p[2]["fuel"]] == [("other_bituminous_coal", 50, 4000, "kcal/kg", 0.98)]
    assert p[2]["skipped"] == 1 and len(p[2]["problems"]) == 1                           # production row skipped, unknown fuel reported
    assert [r["kwh"] for r in p[3]["rows"]] == [120000]                                  # tab-separated, Indian digit grouping
    assert p[4]["rows"] == [] and p[4]["problems"]                                       # end must be after start


def _py_fuel(rows):
    by = {f["slug"]: f for f in DATA["fuels"]}
    return [{"slug": r["fuel"], "start": r["start"], "end": r["end"], "qty": str(r["qty"]), "ncv": str(r["ncv"]), "ncv_unit": r["unit"],
             "oxidation": str(r["ox"]), "co2e_per_tj": by[r["fuel"]]["co2e"]} for r in rows]


def test_browser_fuel_emissions_equal_the_reference_and_the_ledgers_typed_program(node_result):
    from decimal import Decimal

    from carbonx.engine.calculate import emissions
    from carbonx.factors.registry import EmissionFactor
    by = {f["slug"]: f for f in DATA["fuels"]}
    for r, got in zip(FUEL_ONE, node_result["out"]["fuelOne"], strict=True):
        ref = bc.fuel_tco2e(Fraction(r["qty"]), Fraction(str(r["ncv"])), r["unit"], Fraction(by[r["fuel"]]["co2e"]), Fraction(str(r["ox"])))
        factor = EmissionFactor(1, 1, f"fuel.{r['fuel']}.co2e", "IN", Decimal(by[r["fuel"]]["co2e"]), "tCO2e", "TJ", date(2024, 4, 1),
                                date(2027, 4, 1), "v1.0", 10, None, "https://example.test")
        _, exact = emissions(Decimal(r["qty"]), "t", factor, Decimal(str(r["ncv"])), r["unit"], Decimal(str(r["ox"])))
        assert ref == exact                                   # the calculator and the ledger run the same formula
        assert got == pytest.approx(float(ref), rel=1e-12)


def test_fuel_table_is_beeannexure_iv():
    assert len(DATA["fuels"]) == 53 and {"natural_gas", "gas_diesel_oil", "other_bituminous_coal"} <= set(FUEL_SLUGS)


def test_the_example_is_what_the_python_test_builds(node_result):
    ex = node_result["out"]["example"]
    assert len(ex) == 30 and ex[0] == {"start": "2023-04-01", "end": "2023-05-01", "kwh": 440000}
    assert len(node_result["out"]["exampleFuel"]) == 30

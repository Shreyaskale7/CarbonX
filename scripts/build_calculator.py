"""Build the single-file bills calculator: frontend/calculator.template.html + the CEA factor table.

    python scripts/build_calculator.py            # -> src/carbonx/api/static/calculator.html
    python scripts/build_calculator.py --check    # fail unless the built file is what the template and data give

The factor table is the series CarbonX applies to electricity, read from data/cea/factors.csv: for each financial year
every published value, oldest version first, with its workbook cell. No database, no network.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from carbonx.compliance import bills_calc

TEMPLATE = ROOT / "frontend" / "calculator.template.html"
TARGET = ROOT / "src" / "carbonx" / "api" / "static" / "calculator.html"


def data() -> dict:
    with (ROOT / "data" / "cea" / "versions.csv").open(encoding="utf-8", newline="") as fh:
        order = {v["version_label"]: int(v["version_ordinal"]) for v in csv.DictReader(fh)}
    with (ROOT / "data" / "cea" / "factors.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["factor_key"] == bills_calc.SERIES and r["geography"] == "IN"]
    table: dict[str, list[dict]] = {}
    for r in sorted(rows, key=lambda r: (r["fy"], order[r["version_label"]])):
        table.setdefault(r["fy"], []).append({"v": r["version_label"], "value": r["value"], "cell": r["cell"]})
    with (ROOT / "data" / "bee" / "fuel_factors.csv").open(encoding="utf-8", newline="") as fh:
        fuels = [{"slug": r["slug"], "name": r["fuel"], "co2e": r["co2e_t_per_tj"], "page": r["page"]} for r in csv.DictReader(fh)]
    case = json.loads((ROOT / "data" / "public_bills" / "case_study.json").read_text(encoding="utf-8"))
    return {"series": bills_calc.SERIES, "unit": bills_calc.UNIT, "note": bills_calc.NOTE, "table": table, "fuels": fuels, "case_study": case}


def render() -> str:
    blob = (json.dumps(data(), separators=(",", ":"), ensure_ascii=False)
            .replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    t = TEMPLATE.read_text(encoding="utf-8")
    assert t.count("__DATA__") == 1
    return t.replace("__DATA__", blob)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    built = render()
    if a.check:
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != built:
            sys.exit("calculator.html is stale: run scripts/build_calculator.py")
        print("calculator.html is its template plus the CEA factor table")
    else:
        TARGET.write_text(built, encoding="utf-8", newline="\n")
        print("wrote", TARGET)

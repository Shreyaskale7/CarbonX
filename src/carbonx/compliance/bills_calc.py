"""Bills to emissions, and how much of a reduction is the user's and how much is the grid's.

    python -m carbonx.compliance.bills_calc sheet.json      # re-check a calculation sheet from the browser calculator

Pure, exact (fractions), no database. This is the reference for the arithmetic in the browser page
(frontend/calculator.template.html); tests/test_calculator.py checks that the two agree.

Inputs are billing periods [start, end) with kWh. Each period's kWh is spread evenly over its days, so a bill that
straddles a month or a financial year (April to March) is split in proportion to days. Emissions of a period are
kWh / 1000 x the CEA grid factor (tCO2/MWh) of the financial year the day falls in.

Decomposition. For a baseline year b and a comparison year c, with electricity E and factor f,
    E_c f_c - E_b f_b  =  (E_c - E_b) f_b   +   E_c (f_c - f_b)
                          your use              the grid
The identity is exact. "Like for like" compares only the calendar months present in both years.

Not verification: it uses one national series and the user's own figures. It says nothing about whether the bills are true.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import date, timedelta
from fractions import Fraction
from typing import Any

SCHEMA = "carbonx.bills_sheet/1"
SERIES = "grid.weighted_avg_incl_re_captive.incl_imports"
UNIT = "tCO2/MWh"
NOTE = ("Research prototype. Decision support for an accredited verifier; not verification or assurance. "
        "Uses CEA's all-India weighted average including renewables and captive generation. The bills are the user's own figures.")


def fy_label(d: date) -> str:
    y = d.year if d.month >= 4 else d.year - 1
    return f"FY{y}-{(y + 1) % 100:02d}"


def month_index(d: date) -> int:
    """April is 0, March is 11."""
    return (d.month + 8) % 12


def allocate(rows: list[tuple[date, date, Fraction]]) -> dict[tuple[str, int], Fraction]:
    """kWh per (financial year, month index), each period spread evenly over its days."""
    out: dict[tuple[str, int], Fraction] = {}
    for start, end, kwh in rows:
        n = (end - start).days
        if n <= 0:
            raise ValueError("a billing period must end after it starts")
        per_day = kwh / n
        d = start
        while d < end:
            key = (fy_label(d), month_index(d))
            out[key] = out.get(key, Fraction(0)) + per_day
            d += timedelta(days=1)
    return out


Table = dict[str, list[dict[str, Any]]]   # fy -> factor rows, oldest version first: {"v", "value", "cell"}


def pick(table: Table, fy: str, policy: str) -> dict[str, Any] | None:
    """The factor row for a year: the newest or earliest available registry row ('latest' / 'first'); not filing-date selection."""
    if policy not in ("latest", "first"):
        raise ValueError("policy is 'latest' or 'first'")
    rows = table.get(fy)
    if not rows:
        return None
    return rows[0] if policy == "first" else rows[-1]


def per_fy(alloc: dict[tuple[str, int], Fraction], table: Table, policy: str,
           fuel: dict[tuple[str, int], Fraction] | None = None) -> dict[str, dict[str, Any]]:
    fuel = fuel or {}
    out: dict[str, dict[str, Any]] = {}
    for fy in sorted({k[0] for k in alloc} | {k[0] for k in fuel}):
        months = sorted(m for (f, m) in alloc if f == fy)
        kwh = sum((v for (f, _), v in alloc.items() if f == fy), Fraction(0))
        row = pick(table, fy, policy)
        out[fy] = {"kwh": kwh, "months": months, "factor_row": row,
                   "tco2": None if row is None else kwh / 1000 * Fraction(row["value"]),
                   "scope1": sum((v for (f, _), v in fuel.items() if f == fy), Fraction(0))}
    return out


def compare(alloc: dict[tuple[str, int], Fraction], table: Table, policy: str, base: str, cur: str,
            like_for_like: bool = True, fuel: dict[tuple[str, int], Fraction] | None = None) -> dict[str, Any]:
    fb, fc = pick(table, base, policy), pick(table, cur, policy)
    if fb is None or fc is None:
        raise ValueError("no factor for one of the two years")
    mb = {m for (f, m) in alloc if f == base}
    mc = {m for (f, m) in alloc if f == cur}
    months = sorted(mb & mc) if like_for_like else None
    if like_for_like and not months:
        raise ValueError("the two years have no month in common")
    kb = sum((v for (f, m), v in alloc.items() if f == base and (months is None or m in months)), Fraction(0))
    kc = sum((v for (f, m), v in alloc.items() if f == cur and (months is None or m in months)), Fraction(0))
    f_b, f_c = Fraction(fb["value"]), Fraction(fc["value"])
    e_b, e_c = kb / 1000 * f_b, kc / 1000 * f_c
    use, grid = (kc - kb) / 1000 * f_b, kc / 1000 * (f_c - f_b)
    assert use + grid == e_c - e_b
    fuel = fuel or {}

    def s1(fy: str) -> Fraction:
        return sum((v for (f, m), v in fuel.items() if f == fy and (months is None or m in months)), Fraction(0))
    s1_b, s1_c = s1(base), s1(cur)
    return {"scope1_base": s1_b, "scope1_cur": s1_c, "scope1_change": s1_c - s1_b, "total_change": e_c - e_b + s1_c - s1_b,
            "your_use_total": use + s1_c - s1_b,"base": base, "cur": cur, "like_for_like": like_for_like, "months": months, "kwh_base": kb, "kwh_cur": kc,
            "factor_base": f_b, "factor_cur": f_c, "tco2_base": e_b, "tco2_cur": e_c,
            "change": e_c - e_b, "your_use": use, "the_grid": grid}


def fuel_tco2e(qty: Fraction, ncv: Fraction, ncv_unit: str, co2e_per_tj: Fraction, oxidation: Fraction = Fraction(1)) -> Fraction:
    """Scope 1 fuel: quantity (tonnes) x net calorific value x BEE Annexure IV factor (tCO2e/TJ) x oxidation factor.

    Same formula as the ledger's typed program (carbonx.engine.calculate.emissions); tests check the two agree."""
    if ncv_unit == "kcal/kg":
        tj = qty * ncv * Fraction(41868, 10**10)          # 1 t x 1 kcal/kg = 4.1868e-6 TJ
    elif ncv_unit == "GJ/t":
        tj = qty * ncv / 1000
    else:
        raise ValueError("NCV unit is kcal/kg or GJ/t")
    if not 0 < oxidation <= 1 or ncv <= 0 or qty < 0:
        raise ValueError("need quantity >= 0, NCV > 0 and an oxidation factor in (0, 1]")
    return tj * co2e_per_tj * oxidation


def fuel_allocate(fuel_rows: list[dict[str, Any]]) -> dict[tuple[str, int], Fraction]:
    """tCO2e per (financial year, month index) from fuel rows, each spread evenly over its days."""
    out: dict[tuple[str, int], Fraction] = {}
    for r in fuel_rows:
        e = fuel_tco2e(Fraction(r["qty"]), Fraction(r["ncv"]), r["ncv_unit"], Fraction(r["co2e_per_tj"]), Fraction(r.get("oxidation", "1")))
        for k, v in allocate([(date.fromisoformat(r["start"]), date.fromisoformat(r["end"]), e)]).items():
            out[k] = out.get(k, Fraction(0)) + v
    return out


def readings(table: Table, base: str) -> list[tuple[str, Fraction]]:
    """Illustrative factor sensitivity for FY2025-26; not a compliance-rule determination."""
    def row(fy: str, v: str) -> Fraction | None:
        return next((Fraction(r["value"]) for r in table.get(fy, []) if r["v"] == v), None)
    fb = pick(table, base, "latest")
    out = []
    if fb:
        out.append(("same factor as the baseline year", Fraction(fb["value"])))
    a, b = row("FY2024-25", "v21.0"), row("FY2025-26", "v22.0")
    if a is not None:
        out.append(("FY2024-25 factor in registry version v21", a))
    if b is not None:
        out.append(("FY2025-26 factor in registry version v22", b))
    return out


# ---- the sheet the page downloads, and its re-check --------------------------------------------------------

def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sheet_hash(sheet: dict[str, Any]) -> str:
    body = {k: v for k, v in sheet.items() if k != "sha256"}
    return hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


def _rows(sheet: dict[str, Any]) -> list[tuple[date, date, Fraction]]:
    return [(date.fromisoformat(r["start"]), date.fromisoformat(r["end"]), Fraction(r["kwh"])) for r in sheet["rows"]]


def verify(sheet: dict[str, Any], tol: float = 1e-6) -> list[str]:
    """Problems found re-deriving a sheet from its own rows and factor rows; empty means it checks out."""
    bad: list[str] = []
    if sheet.get("schema") != SCHEMA:
        return ["not a CarbonX bills sheet"]
    if sheet.get("sha256") != sheet_hash(sheet):
        bad.append("the sheet's SHA-256 does not match its contents: it was changed after it was made")
    table: Table = {fy: [{"v": r["version"], "value": r["value"], "cell": r["cell"]}] for fy, r in sheet["factors"].items()}
    alloc = allocate(_rows(sheet))
    fuel = fuel_allocate(sheet.get("fuel_rows", []))
    got = per_fy(alloc, table, "latest", fuel)   # the sheet carries exactly one factor row per year, whichever policy chose it
    for fy, d in sheet["per_fy"].items():
        want = got.get(fy)
        if want is None or want["tco2"] is None:
            bad.append(f"{fy}: cannot be recomputed")
        elif abs(float(want["tco2"]) - float(d["tco2"])) > tol * max(1.0, abs(float(want["tco2"]))):
            bad.append(f"{fy}: stated {d['tco2']} tCO2, recomputed {float(want['tco2']):.6f}")
    for fy, d in sheet["per_fy"].items():
        want = got.get(fy)
        if want is not None and abs(float(want["scope1"]) - float(d.get("scope1_tco2", "0"))) > tol * max(1.0, abs(float(want["scope1"]))):
            bad.append(f"{fy}: stated Scope 1 {d.get('scope1_tco2')} tCO2e, recomputed {float(want['scope1']):.6f}")
    for fy, cov in sheet.get("covered_kwh", {}).items():
        want = got.get(fy)
        if want is None or want["factor_row"] is None:
            bad.append(f"{fy}: covered kWh given for a year with no factor")
            continue
        covered = Fraction(cov)
        if not 0 <= covered <= want["kwh"]:
            bad.append(f"{fy}: covered kWh {cov} is outside 0 to the year's electricity")
            continue
        market = (want["kwh"] - covered) / 1000 * Fraction(want["factor_row"]["value"])
        stated = sheet["per_fy"][fy].get("market_tco2")
        if stated is None or abs(float(market) - float(stated)) > tol * max(1.0, abs(float(market))):
            bad.append(f"{fy}: stated market-based {stated} tCO2, recomputed {float(market):.6f}")
    c = sheet.get("comparison")
    if c:
        r = compare(alloc, table, "latest", c["base"], c["cur"], c["like_for_like"], fuel)
        for k in ("change", "your_use", "the_grid", "scope1_change", "total_change"):
            if k not in c:
                continue
            if abs(float(r[k]) - float(c[k])) > tol * max(1.0, abs(float(r[k]))):
                bad.append(f"comparison {k}: stated {c[k]}, recomputed {float(r[k]):.6f}")
    return bad


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        sheet = json.load(fh)
    problems = verify(sheet)
    for p in problems:
        print("PROBLEM:", p)
    print("sheet checks out" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

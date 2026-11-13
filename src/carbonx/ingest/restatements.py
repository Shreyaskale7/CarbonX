"""A restatement log for CEA's grid factor: every time a published year's value was restated, the old value, the
new value, the version and date that restated it, and what it moves per 1,000 MWh of electricity.

Pure: reads data/cea/factors.csv and versions.csv. A revision moves a plant's electricity emissions by
E x (new - old) (docs/PAPER_EXPLAINED, paper Section IV), so the last column is exact, not a model.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
USED = "grid.weighted_avg_incl_re_captive.incl_imports"      # the series CarbonX applies to electricity


def _pct(new: Decimal, old: Decimal) -> Decimal:
    return (new - old) / old * 100


def restatements(factors_csv: Path | None = None, versions_csv: Path | None = None,
                 key: str = USED) -> dict:
    """{'steps': one row per restatement, 'by_year': first-to-latest per restated year, 'summary': ...}."""
    factors_csv = factors_csv or ROOT / "data" / "cea" / "factors.csv"
    versions_csv = versions_csv or ROOT / "data" / "cea" / "versions.csv"
    with versions_csv.open(encoding="utf-8", newline="") as fh:
        versions = {v["version_label"]: v for v in csv.DictReader(fh)}
    seen: dict[str, list[tuple[int, str, Decimal]]] = {}
    with factors_csv.open(encoding="utf-8", newline="") as fh:
        for f in csv.DictReader(fh):
            if f["geography"] == "IN" and f["factor_key"] == key:
                seen.setdefault(f["fy"], []).append(
                    (int(versions[f["version_label"]]["version_ordinal"]), f["version_label"], Decimal(f["value"])))
    steps, by_year = [], []
    for fy in sorted(seen):
        obs = sorted(seen[fy])
        for (_, v0, x0), (_, v1, x1) in pairwise(obs):
            if x1 != x0:
                steps.append({"fy": fy, "from_version": v0, "from_value": format(x0, "f"), "to_version": v1,
                              "to_value": format(x1, "f"), "stated_date": versions[v1]["stated_date"],
                              "change_pct": format(_pct(x1, x0), ".4f"),
                              "tco2_per_1000_mwh": format((x1 - x0) * 1000, ".3f")})
        if len(obs) > 1 and obs[-1][2] != obs[0][2]:
            by_year.append({"fy": fy, "first_version": obs[0][1], "first_value": format(obs[0][2], "f"),
                            "latest_version": obs[-1][1], "latest_value": format(obs[-1][2], "f"),
                            "change_pct": format(_pct(obs[-1][2], obs[0][2]), ".4f")})
    years_published = len(seen)
    largest = max(by_year, key=lambda r: abs(Decimal(r["change_pct"])), default=None)
    return {"series": key, "steps": steps, "by_year": by_year,
            "summary": {"years_published": years_published, "years_restated": len(by_year), "restatements": len(steps),
                        "largest_year": None if largest is None else largest["fy"],
                        "largest_abs_change_pct": None if largest is None else format(abs(Decimal(largest["change_pct"])), ".2f")}}

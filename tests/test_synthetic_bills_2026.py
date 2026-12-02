"""The 50-bill synthetic set: labels equal what each bill prints, and nothing in it claims to be real. No database."""
import csv
import re
from collections import Counter
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "data" / "synthetic_bills_2026"


def test_fifty_bills_ten_utilities_five_each_all_labelled_synthetic():
    labels = list(csv.DictReader((DIR / "labels.csv").open(encoding="utf-8")))
    assert len(labels) == 50
    assert sorted(Counter(r["utility"] for r in labels).values()) == [5] * 10
    for r in labels:
        text = (DIR / r["file"]).read_text(encoding="utf-8")
        assert "Synthetic sample" in text
        assert re.search(rf"Total Billed Consumption {int(r['consumption_kwh']):,} kWh", text)
        slots = [int(x.replace(",", "")) for x in re.findall(r"\)\s+([\d,]{5,}) \d+\.\d%", text)]
        assert sum(slots) == int(r["consumption_kwh"]), r["file"]

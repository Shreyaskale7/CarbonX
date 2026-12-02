"""Split a PDF of 50 synthetic industrial bills into one text file per bill, with a labels file.

    python scripts/prepare_synthetic_bills_2026.py "C:/Users/<you>/Downloads/50_industrial_electricity_bills.pdf"

Writes data/synthetic_bills_2026/NN.txt and labels.csv (utility, bill number, billing period, total kWh, net payable).
The PDF says on every page that it is a synthetic sample (fictional consumers, one template, 10 utilities x 5 bills);
nothing here is a real bill and no accuracy on it may be described as accuracy on real bills.
"""
import csv
import logging
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "synthetic_bills_2026"


def label(text: str) -> dict[str, str]:
    """The ground truth printed on a bill's own page."""
    return {
        "utility": text.split("(")[0].strip(),
        "bill_no": re.search(r"Bill No: (\S+)", text)[1],
        "billing_period": re.search(r"Billing Period: ([A-Za-z]+ \d{4})", text)[1],
        "consumption_kwh": re.search(r"Total Billed Consumption ([\d,]+) kWh", text)[1].replace(",", ""),
        "net_payable_inr": re.search(r"NET PAYABLE AMOUNT \S+ ([\d,]+\.\d\d)", text)[1].replace(",", ""),
    }


def main() -> None:
    import pdfplumber
    logging.disable(logging.WARNING)
    with pdfplumber.open(sys.argv[1]) as pdf:
        pages = [p.extract_text() or "" for p in pdf.pages]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, text in enumerate(pages, 1):
        if "Synthetic sample" not in text:
            sys.exit(f"page {i} does not say it is synthetic; refusing to store it")
        (OUT / f"{i:02d}.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
        rows.append({"file": f"{i:02d}.txt", **label(text)})
    with (OUT / "labels.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} bills to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Local diagnostic on institution-published bills; not a validated benchmark.

Uses AI-transcribed labels pending independent human review. Trains exclusively
on the existing synthetic training corpus, never on these collected bills.
Raw documents and detailed results remain under git-ignored data/bills/.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from carbonx.extraction.extract import ConsumptionModel, baseline
from carbonx.extraction.synthetic import TRAIN, corpus


def matches(value: float | None, expected: float) -> bool:
    return value is not None and math.isclose(
        float(value), expected, rel_tol=0, abs_tol=1e-8,
    )


def main() -> None:
    with (ROOT / "data/public_bills/manifest.csv").open(encoding="utf-8") as f:
        bills = list(csv.DictReader(f))
    labelled = [b for b in bills if b["consumption_kwh"] != ""]
    missing = [b["id"] for b in labelled if not (ROOT / b["local_text"]).exists()]
    if missing:
        raise SystemExit(f"Local bill files missing: {missing}")
    samples = corpus(100, TRAIN, seed=20260926)
    model = ConsumptionModel()
    model.fit_leave_one_layout_out(
        [s.text for s in samples], [s.kwh for s in samples],
        [s.layout for s in samples],
    )
    rows = []
    for bill in labelled:
        text = (ROOT / bill["local_text"]).read_text(encoding="utf-8")
        prediction = model.predict(text)
        rule = baseline(text)
        expected = float(bill["consumption_kwh"])

        rows.append({
            "id": bill["id"], "supplier": bill["supplier"],
            "label_basis": bill["label_basis"], "expected_kwh": expected,
            "predicted_kwh": prediction.value, "correct": matches(prediction.value, expected),
            "confidence": prediction.confidence,
            "needs_review": getattr(prediction, "needs_review", False),
            "rule_kwh": rule.value, "rule_correct": matches(rule.value, expected),
        })
    summary: dict[str, dict[str, int]] = defaultdict(
        lambda: {"n": 0, "correct": 0, "rule_correct": 0,
                 "review_flagged": 0, "wrong_unflagged": 0},
    )
    for row in rows:
        stats = summary[row["supplier"]]
        stats["n"] += 1
        stats["correct"] += int(row["correct"])
        stats["rule_correct"] += int(row["rule_correct"])
        stats["review_flagged"] += int(row["needs_review"])
        stats["wrong_unflagged"] += int(not row["correct"] and not row["needs_review"])
    result = {
        "status": "LOCAL DIAGNOSTIC; AI labels; human review pending",
        "training": "Existing synthetic TRAIN layouts only; seed 20260926; 100/layout",
        "scope": "Bill first-page text, native PDF text where available, otherwise OCR; preliminary redaction",
        "limits": [
            "Convenience sample from five institutions, not representative of India.",
            "Repeated layouts, customers and a linked revision pair are correlated.",
            "Solar supply and grid-import labels have different meanings.",
            "Human label review and redistribution permission are not established.",
            "No model tuning or production changes were made from this diagnostic.",
        ],
        "collected": len(bills), "labelled": len(labelled),
        "summary": dict(summary), "rows": rows,
    }
    out = ROOT / "data/bills/public_real_20261215/evaluation.json"
    out.write_text(json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8")
    print(result["status"])
    print(json.dumps(dict(summary), indent=2))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()

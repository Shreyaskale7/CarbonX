"""Score the extractor on public SAMPLE bills (utility specimens, not real customers' bills).

    python scripts/eval_public_samples.py            # reads data/bills/public_samples/ (git-ignored, never committed)

Folder holds NAME.txt (bill text; PDFs via pdfplumber, images via scripts/ocr_to_text.py) and labels.json
{"NAME": kwh}. Labels are read by hand from the printed figure and need a person to confirm them.
Two models, both scored on bills they have never seen: trained on synthetic bills only, and also on the
JdVVNL real-bill candidates in data/bills/work/candidates (if present). Prints a table; writes nothing.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from eval_real_bills import load

from carbonx.extraction.extract import ConsumptionModel, baseline
from carbonx.extraction.synthetic import TRAIN, corpus

DIR = ROOT / "data" / "bills" / "public_samples"
CANDIDATES = ROOT / "data" / "bills" / "work" / "candidates"


def fit(extra: list[dict]) -> ConsumptionModel:
    s = corpus(100, TRAIN, seed=20260926)
    m = ConsumptionModel()
    m.fit_leave_one_layout_out([x.text for x in s] + [b["text"] for b in extra], [x.kwh for x in s] + [b["kwh"] for b in extra],
                               [x.layout for x in s] + [100 + int(i * 3 / max(len(extra), 1)) for i in range(len(extra))])
    return m


def main() -> None:
    labels = json.loads((DIR / "labels.json").read_text(encoding="utf-8"))
    bills = {n: (DIR / f"{n}.txt").read_text(encoding="utf-8") for n in labels}
    real = load(CANDIDATES, local_analysis=True) if CANDIDATES.exists() else []
    models = {"synthetic only": fit([]), "synthetic + JdVVNL real": fit(real)}
    print(f"{len(bills)} public sample bills; {len(real)} JdVVNL bills used for the second model\n")
    print(f"{'bill':26} {'label':>9} {'rule':>9}  " + "  ".join(f"{k:>34}" for k in models))
    right = dict.fromkeys(models, 0)
    silent = dict.fromkeys(models, 0)             # wrong AND not sent to review
    for n, t in bills.items():
        row = f"{n:26} {labels[n]:>9,.0f} {baseline(t).value!s:>9}  "
        for k, m in models.items():
            p = m.predict(t)
            ok = p.value == labels[n]
            right[k] += ok
            silent[k] += (not ok) and not getattr(p, "needs_review", False)
            flag = " REVIEW" if getattr(p, "needs_review", False) else ""
            row += f"{('ok ' if ok else 'no ') + str(p.value) + ' @' + format(p.confidence or 0, '.2f') + flag:>34}"
        print(row)
    print("\ncorrect: " + ", ".join(f"{k} {v}/{len(bills)}" for k, v in right.items()))
    print("wrong and not sent to review: " + ", ".join(f"{k} {v}" for k, v in silent.items()))


if __name__ == "__main__":
    main()

"""Write docs/sample_evidence_pack.zip: an evidence pack for the console's sample report (synthetic plant, fictional target).

    python scripts/sample_evidence_pack.py

It uses the same sample scenario as the console's BEE forms page (scripts/build_console.bee_forms), so the two agree.
Check it:  unzip, then  python verify_pack.py  (stdlib only)  or  python verify_pack.py --recompute  (with CarbonX).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from carbonx.compliance import evidence_pack

CONSOLE = ROOT / "src" / "carbonx" / "api" / "static" / "console.html"
OUT = ROOT / "docs" / "sample_evidence_pack.zip"


def sample_files() -> dict[str, bytes]:
    """The sample pack's files, from the console's embedded report and its fictional 'target 2% below actual' scenario."""
    page = CONSOLE.read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', page, re.DOTALL).group(1))
    rep = next(r for r in data["reports"] if r["id"] == data["bee"]["report_id"])
    out = json.loads(rep["output"])
    fid = out["facilities"][0]["facility_id"]
    below = next(s for s in data["bee"]["scenarios"] if s["id"] == "below")
    tags = {ln["activity_id"]: {"tag_id": 0, "boundary": "inside", "basis": "sample: all activities taken as inside the gate"}
            for ln in out["lines"]}
    return evidence_pack.build(rep["output"], rep["sha256"], targets={fid: below["entitlement"]["target"]},
                               baselines={}, tags=tags, sample=True)


def main() -> None:
    files = sample_files()
    problems = evidence_pack.verify(files) + evidence_pack.recompute(files)
    if problems:
        sys.exit("; ".join(problems))
    OUT.write_bytes(evidence_pack.to_zip(files))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(files)} files")


if __name__ == "__main__":
    main()

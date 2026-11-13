"""Evidence pack and restatement log: pure tests on the console's sample report (no database)."""
import hashlib
import json
import subprocess
import sys
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from carbonx.compliance import evidence_pack
from carbonx.ingest.restatements import restatements

pytestmark = pytest.mark.skipif(not (ROOT / "src/carbonx/api/static/console.html").exists(), reason="console not built")


@pytest.fixture(scope="module")
def files():
    from sample_evidence_pack import sample_files
    return sample_files()


def test_pack_verifies_and_recomputes(files):
    assert evidence_pack.verify(files) == []
    assert evidence_pack.recompute(files) == []


def test_every_card_matches_the_report(files):
    cards = json.loads(files["calculations.json"])["cards"]
    assert cards and all(c["matches_report"] for c in cards)


def test_zip_is_deterministic(files):
    assert evidence_pack.to_zip(files) == evidence_pack.to_zip(dict(files))


def test_tampering_is_caught(files):
    bad = dict(files)
    bad["entitlement.json"] = bad["entitlement.json"].replace(b"0", b"1", 1)
    assert any("entitlement.json" in p for p in evidence_pack.verify(bad))
    bad = dict(files)
    bad["report.json"] = bad["report.json"] + b" "
    assert any("report.json" in p for p in evidence_pack.verify(bad))


def test_refuses_a_report_that_does_not_hash(files):
    with pytest.raises(ValueError):
        evidence_pack.build(files["report.json"].decode(), hashlib.sha256(b"x").hexdigest(), targets={}, baselines={}, tags={})


def test_standalone_script_runs(files, tmp_path):
    with zipfile.ZipFile(BytesIO(evidence_pack.to_zip(files))) as z:
        z.extractall(tmp_path)
    script = tmp_path / evidence_pack.FOLDER / "verify_pack.py"
    ok = subprocess.run([sys.executable, "-I", str(script)], capture_output=True, text=True, check=False)
    assert ok.returncode == 0, ok.stdout
    (script.parent / "form_a.json").write_bytes(b"{}")
    bad = subprocess.run([sys.executable, "-I", str(script)], capture_output=True, text=True, check=False)
    assert bad.returncode == 1 and "form_a.json" in bad.stdout


def test_restatement_largest_matches_paper_macro():
    r = restatements()
    paper = (ROOT / "paper" / "numbers.tex").read_text(encoding="utf-8")
    assert r["summary"]["largest_year"] == "FY2020-21"
    assert f"{{{r['summary']['largest_abs_change_pct']}}}" in paper
    assert all(s["from_value"] != s["to_value"] for s in r["steps"])

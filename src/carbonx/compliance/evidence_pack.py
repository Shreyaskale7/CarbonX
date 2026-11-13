"""An evidence pack: one report, everything a verifier needs to check it, and a one-command re-check.

    python -m carbonx.compliance.evidence_pack --report 6 --out pack.zip     # needs the database
    unzip pack.zip && cd carbonx_evidence_pack && python verify_pack.py      # stdlib only, no CarbonX needed
    python verify_pack.py --recompute                                        # also rebuilds the forms with CarbonX

The pack holds the saved report text exactly as stored, its SHA-256, a calculation card for every figure (the typed
program, the pinned factor row, the document fingerprint), the Form I and Form A drafts, the credits, the boundary
tags, targets and baselines read as of the report's time, and a manifest of every file's SHA-256. The zip is
deterministic: the same inputs give the same bytes. It is decision support for an accredited verifier: it does not
verify anything and it is not Form B.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
from typing import Any

from carbonx.compliance import entitlement, form_a, form_i
from carbonx.compliance.figures import line_program
from carbonx.engine.calculate import round6

SCHEMA = "carbonx.evidence_pack/1"
FOLDER = "carbonx_evidence_pack"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)

VERIFY_PY = '''"""Re-check this evidence pack. Standard library only.

    python verify_pack.py              # every file matches the manifest, and the report matches its SHA-256
    python verify_pack.py --recompute  # also rebuild entitlement, Form I, Form A and the calculation cards with CarbonX
"""
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
problems = []
manifest = json.loads((here / "MANIFEST.json").read_text(encoding="utf-8"))
files = {}
for name, meta in manifest["files"].items():
    path = here / name
    if not path.is_file():
        problems.append(f"{name}: missing")
        continue
    data = path.read_bytes()
    files[name] = data
    if hashlib.sha256(data).hexdigest() != meta["sha256"] or len(data) != meta["bytes"]:
        problems.append(f"{name}: does not match the manifest")
for extra in sorted(p.name for p in here.iterdir() if p.is_file() and p.name not in manifest["files"]
                    and p.name not in ("MANIFEST.json", "__pycache__")):
    problems.append(f"{extra}: not in the manifest")
if "report.json" in files and "report.sha256" in files:
    if hashlib.sha256(files["report.json"]).hexdigest() != files["report.sha256"].decode().strip():
        problems.append("report.json: does not hash to report.sha256")
if "--recompute" in sys.argv and not problems:
    try:
        from carbonx.compliance import evidence_pack
    except ImportError:
        problems.append("--recompute needs CarbonX installed (pip install -e .)")
    else:
        problems += evidence_pack.recompute(files)
print("PROBLEMS:" if problems else "OK: every file matches its manifest and the report matches its SHA-256"
      + ("; the forms and cards were rebuilt and are identical" if "--recompute" in sys.argv else ""))
for p in problems:
    print("  -", p)
sys.exit(1 if problems else 0)
'''


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(obj: Any) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def calculation_cards(report: dict[str, Any]) -> list[dict[str, Any]]:
    """One card per report line: the inputs it pinned, the typed program, the exact result, and whether it
    equals the figure printed in the report."""
    cards = []
    for line in report["lines"]:
        program, exact = line_program(line)
        result = format(round6(exact), "f")
        card = {k: line[k] for k in ("activity_id", "facility_id", "activity_type", "scope", "period", "quantity",
                                     "unit", "document_sha256", "meter", "factor") if k in line}
        card.update({k: line[k] for k in ("ncv", "ncv_unit", "oxidation_factor") if k in line})
        card.update({"program": program, "result_tco2e": result, "printed_in_report": line["tco2e"],
                     "matches_report": result == line["tco2e"]})
        cards.append(card)
    return cards


def _readme(report: dict[str, Any], sample: bool) -> str:
    banner = ("SAMPLE: synthetic plant and fictional targets. Not a filing, not signed, not Form B.\n\n" if sample else "")
    return (f"{banner}CarbonX evidence pack: report for {report['compliance_year']}, policy {report['policy']}, "
            f"as of {report['as_of']}.\n\n"
            "What is here\n"
            "  report.json            the saved report text, exactly as stored (report.sha256 is its fingerprint)\n"
            "  calculations.json      one card per figure: pinned inputs, the typed program, the exact result\n"
            "  entitlement.json       credits earned or owed: (target - actual intensity) x production, in tonnes\n"
            "  form_i.json, form_a.json  drafts of the figures BEE's Form I and Form A ask for\n"
            "  boundary_tags.json     which activities are inside the gate-to-gate boundary, and why\n"
            "  targets_and_baselines.json  the target and baseline read as of the report's time, with sources\n"
            "  MANIFEST.json          the SHA-256 of every file above\n"
            "  verify_pack.py         re-checks all of it\n\n"
            "How to check\n"
            "  python verify_pack.py              needs only Python\n"
            "  python verify_pack.py --recompute  also rebuilds the forms and cards with CarbonX and compares byte for byte\n\n"
            "What this is not\n"
            "  It does not verify emissions and is not Form B or any assurance opinion. A target marked 'assumed' was not\n"
            "  read from a notification. No certificate count is given: BEE's file does not define one certificate.\n")


def build(report_output: str, report_sha256: str, *, targets: dict[int, dict[str, Any]],
          baselines: dict[int, dict[str, Any]], tags: dict[int, dict[str, Any]], sample: bool = False) -> dict[str, bytes]:
    """All the files of a pack, by name. The report must hash to the SHA-256 it is stored under."""
    if _sha(report_output.encode("utf-8")) != report_sha256:
        raise ValueError("the report text does not hash to its stored SHA-256; refusing to build a pack from it")
    report = json.loads(report_output)
    ent = entitlement.entitlements(report_output, targets, baselines, tags)
    files = {
        "report.json": report_output.encode("utf-8"),
        "report.sha256": (report_sha256 + "\n").encode("ascii"),
        "calculations.json": _json({"schema": SCHEMA, "cards": calculation_cards(report)}),
        "entitlement.json": ent.encode("utf-8"),
        "form_i.json": form_i.form_i(report_output, tags).encode("utf-8"),
        "form_a.json": form_a.form_a(ent).encode("utf-8"),
        "boundary_tags.json": _json({str(k): v for k, v in sorted(tags.items())}),
        "targets_and_baselines.json": _json({"targets": {str(k): v for k, v in sorted(targets.items())},
                                             "baselines": {str(k): v for k, v in sorted(baselines.items())}}),
        "README.txt": _readme(report, sample).encode("utf-8"),
        "verify_pack.py": VERIFY_PY.encode("utf-8"),
    }
    manifest = {"schema": SCHEMA, "files": {n: {"sha256": _sha(b), "bytes": len(b)} for n, b in sorted(files.items())}}
    files["MANIFEST.json"] = _json(manifest)
    return files


def verify(files: dict[str, bytes]) -> list[str]:
    """Problems with a pack's files (empty if none): the same checks verify_pack.py makes."""
    problems = []
    manifest = json.loads(files["MANIFEST.json"])
    for name, meta in manifest["files"].items():
        if name not in files:
            problems.append(f"{name}: missing")
        elif _sha(files[name]) != meta["sha256"] or len(files[name]) != meta["bytes"]:
            problems.append(f"{name}: does not match the manifest")
    problems += [f"{n}: not in the manifest" for n in sorted(files) if n not in manifest["files"] and n != "MANIFEST.json"]
    if _sha(files["report.json"]) != files["report.sha256"].decode().strip():
        problems.append("report.json: does not hash to report.sha256")
    return problems


def recompute(files: dict[str, bytes]) -> list[str]:
    """Rebuild entitlement, Form I, Form A and the cards from report.json and the inputs in the pack."""
    report_text = files["report.json"].decode("utf-8")
    tags = {int(k): v for k, v in json.loads(files["boundary_tags.json"]).items()}
    tb = json.loads(files["targets_and_baselines.json"])
    targets = {int(k): v for k, v in tb["targets"].items()}
    baselines = {int(k): v for k, v in tb["baselines"].items()}
    ent = entitlement.entitlements(report_text, targets, baselines, tags)
    rebuilt = {"entitlement.json": ent.encode("utf-8"),
               "form_i.json": form_i.form_i(report_text, tags).encode("utf-8"),
               "form_a.json": form_a.form_a(ent).encode("utf-8"),
               "calculations.json": _json({"schema": SCHEMA, "cards": calculation_cards(json.loads(report_text))})}
    return [f"{n}: is not what CarbonX gives for report.json and the inputs in this pack"
            for n, data in rebuilt.items() if data != files[n]]


def to_zip(files: dict[str, bytes]) -> bytes:
    """A deterministic zip: fixed times, sorted names, so equal inputs give equal bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(f"{FOLDER}/{name}", date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name])
    return buf.getvalue()


def for_report(conn: Any, report_id: int) -> dict[str, bytes]:
    """The pack for a stored report, with tags, targets and baselines read AS OF the report's own time."""
    from carbonx.compliance.baseline import baselines_as_of
    from carbonx.compliance.boundary import tags_as_of
    row = conn.execute("SELECT org_id, compliance_year, as_of, output, output_sha256 FROM report"
                       " WHERE report_id = %s", (report_id,)).fetchone()
    if row is None:
        raise LookupError(f"no report {report_id}")
    org_id, fy, as_of, output, sha = row
    ids = [ln["activity_id"] for ln in json.loads(output)["lines"]]
    return build(output, sha, targets=entitlement.targets_as_of(conn, org_id, fy, as_of),
                 baselines=baselines_as_of(conn, org_id, as_of), tags=tags_as_of(conn, ids, as_of))


def main() -> None:
    import psycopg

    from carbonx import db
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with psycopg.connect(db.url()) as conn:
        files = for_report(conn, args.report)
    problems = verify(files) + recompute(files)
    if problems:
        raise SystemExit("; ".join(problems))
    data = to_zip(files)
    with open(args.out, "wb") as fh:
        fh.write(data)
    print(f"wrote {args.out}: {len(files)} files, zip SHA-256 {_sha(data)[:16]}")


if __name__ == "__main__":
    main()

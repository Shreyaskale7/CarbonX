"""Load monthly activity and production from a CSV. See carbonx.ingest.activity_csv for the columns.

    python scripts/load_activity_csv.py data/templates/activity_template.csv --dry-run
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from carbonx.ingest import activity_csv


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", type=Path)
    ap.add_argument("--dry-run", action="store_true", help="check every row, write nothing")
    ap.add_argument("--actor", default="load_activity_csv")
    ap.add_argument("--reason", default="monthly figures loaded from CSV")
    args = ap.parse_args()
    rows = activity_csv.read(args.csv)
    bad = {i: p for i, r in enumerate(rows, start=2) if (p := activity_csv.problems(r))}
    for i, p in bad.items():
        print(f"line {i}: refused: {'; '.join(p)}")
    if bad or args.dry_run:
        print(f"{len(rows) - len(bad)} of {len(rows)} rows are valid; nothing written"
              + (" (dry run)" if args.dry_run else ""))
        raise SystemExit(1 if bad else 0)
    import psycopg

    from carbonx import db
    with psycopg.connect(db.url()) as conn:
        wanted = sorted({int(r["facility_id"]) for r in rows})
        known = {f for (f,) in conn.execute("SELECT facility_id FROM facility WHERE facility_id = ANY(%s)", (wanted,))}
        if missing := [f for f in wanted if f not in known]:
            sys.exit(f"no such facility: {missing}; nothing written")
        ids = activity_csv.load(conn, rows, actor=args.actor, reason=args.reason)
        conn.commit()
    print(f"loaded {len(ids)} rows")


if __name__ == "__main__":
    main()

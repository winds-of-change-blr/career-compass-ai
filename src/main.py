"""CLI entry point:  python -m src.main [--as-of YYYY-MM-DD] [--data-dir DIR] [--workspace DIR] [--keep] [-v]"""
from __future__ import annotations

import argparse
import logging
from datetime import date

from .config import DEFAULT_AS_OF, DEFAULT_DATA_DIR, DEFAULT_WORKSPACE
from .orchestrator import Pipeline


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="L&D competency pipeline")
    ap.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    ap.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    ap.add_argument("--as-of", default=str(DEFAULT_AS_OF), help="ISO date, or 'today'")
    ap.add_argument("--keep", action="store_true", help="keep existing workspace instead of starting fresh")
    ap.add_argument("-v", "--verbose", action="store_true", help="print audit events to the console")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    as_of = date.today() if args.as_of == "today" else date.fromisoformat(args.as_of)
    s = Pipeline(args.data_dir, args.workspace, as_of, fresh=not args.keep).run()

    print(f"\nRun {s['run_id']}  (as of {s['as_of']})")
    print(f"Records: {s['records']} ingested | {len(s['planned'])} planned | "
          f"{len([q for q in s['quarantined'] if q['stage'] != 'schedule_listener'])} quarantined")
    for q in s["quarantined"]:
        print(f"  QUARANTINED {q['id']} at {q['stage']}:")
        for r in q["reasons"]:
            print(f"      - {r}")
    for rid, w in s["warnings"].items():
        print(f"  WARNINGS    {rid}: {', '.join(w)}")
    print("Plan versions:")
    for emp, versions in s["versions"].items():
        print(f"  {emp}: v{versions[0]} -> v{versions[-1]}")
    print("Events: " + ", ".join(f"{e['event_id']}={e['status']}" for e in s["events"]))
    alerts = s["drift"]["alerts"]
    print(f"Drift alerts: {len(alerts)}" + "".join(f"\n  - {a['type']}: {a.get('action', '')}" for a in alerts))
    print(f"Artifacts in {s['workspace']}/ (outputs/before_after.md, audit/audit.jsonl, runs/*.json)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

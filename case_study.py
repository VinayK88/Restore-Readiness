"""Run the published case or a local CSV with its matching policy."""

import argparse
import json
from pathlib import Path

from benchmark import report, run
from restore_readiness import load

ROOT = Path(__file__).resolve().parent


def evaluate_fixture(policy, path=ROOT / "case.csv"):
    rows = load(path)
    return run({**policy, "rows": rows})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--html", action="store_true")
    args = parser.parse_args()
    if bool(args.csv) != bool(args.policy):
        parser.error("provide both --csv and --policy")
    try:
        config = json.loads((args.policy or ROOT / "case.json").read_text(encoding="utf-8"))
        result = evaluate_fixture(config, args.csv or ROOT / "case.csv")
        title = "Local export" if args.csv else "Check-in service recovery (fictional)"
        print(report(result, title) if args.html else json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        parser.error(str(exc))

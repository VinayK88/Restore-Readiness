"""Compare backup freshness and restore drill evidence with recovery objectives."""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("include a UTC offset on every timestamp")
    return dt.astimezone(timezone.utc)


def number(value):
    n = int(value)
    if n <= 0:
        raise ValueError("expected a positive integer")
    return n


def choice(value, *allowed):
    if value not in allowed:
        raise ValueError(f"expected one of {allowed}")
    return value


def unique(rows, *fields):
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in fields)
        if key in seen:
            raise ValueError(f"duplicate key {key}")
        seen.add(key)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"expected columns {FIELDS}")
        rows = []
        for row in reader:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"incomplete or extra fields near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError("empty export")
        return rows


FIELDS = "service,snapshot,drill,result,duration_min,rpo_min,rto_min".split(",")


def analyze(rows, now):
    unique(rows, "service")
    findings = []
    for r in rows:
        age = (now - instant(r["snapshot"])).total_seconds() / 60
        drill = (now - instant(r["drill"])).total_seconds() / 86400
        if min(age, drill) < 0:
            raise ValueError("future snapshot or drill")
        duration = number(r["duration_min"])
        rpo, rto = number(r["rpo_min"]), number(r["rto_min"])
        reasons = []
        if age > rpo:
            reasons.append("snapshot older than RPO")
        if choice(r["result"], "pass", "fail") == "fail":
            reasons.append("failed drill")
        elif duration > rto:
            reasons.append("restore exceeded RTO")
        if drill > 90:
            reasons.append("drill overdue")
        if reasons:
            findings.append(dict(service=r["service"], reasons=reasons,
                                 snapshot_age_min=round(age, 2), rpo_min=rpo,
                                 drill_age_days=round(drill, 2),
                                 duration_min=duration, rto_min=rto))
    return dict(services=len(rows), within_policy=len(rows)-len(findings),
                findings=findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--as-of", type=instant, help="ISO 8601 timestamp with offset")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args()
    if args.csv and not args.as_of:
        parser.error("specify --as-of for your own export")
    try:
        rows = load(args.csv or Path(__file__).with_name("sample.csv"))
        result = analyze(rows, args.as_of or instant("2026-12-01T12:00:00Z"))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(args.fail_on_findings and bool(result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())

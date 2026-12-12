"""Build a self-contained scenario explorer from a validated snapshot."""

import argparse
import csv
import io
import json
from datetime import timedelta
from html import escape
from pathlib import Path
from random import Random

from restore_readiness import FIELDS, analyze, instant, load

ROOT = Path(__file__).resolve().parent
NOW = instant("2026-12-01T12:00Z")
COLOR = "#006f98"
LIGHT = "#74ddea"
RED = "#df605f"
GOLD = "#e69a39"
GRID = "#e5ebf3"


def label(x, y, text, anchor="start"):
    value = "".join(c for c in str(text) if c.isprintable())
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(value)}</text>'


def rect(x, y, w, h, color, title=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}">'
            f'<title>{escape(str(title))}</title></rect>')


def finish(setting, score, metrics, rows, chart):
    rows.sort(key=lambda r: (r[0], r[1][0]))
    svg = ('<svg viewBox="0 0 720 224" role="img" aria-label="' +
           META["chartTitle"] + '">' + "".join(chart) + '</svg>')
    return dict(label=setting, score=score, metrics=metrics, rows=rows, svg=svg)


def build(rows, now, demo=False):
    analyze(rows, now)  # Enforce the same input contract as the CLI.
    runs = scenarios(rows, now)
    source = "Synthetic" if demo else "Local CSV"
    return dict(**META, color=COLOR, light=LIGHT, runs=runs,
                origin=f"{source}   /   {now:%d %b %Y · %H:%M UTC}")


def render(model):
    payload = json.dumps(model, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "template.html").read_text(encoding="utf-8").replace("__MODEL__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--as-of", type=instant)
    parser.add_argument("--format", choices=("html", "json", "csv"), default="html")
    args = parser.parse_args()
    if bool(args.csv) != bool(args.as_of):
        parser.error("supply a CSV and --as-of together or omit both")
    if args.csv and args.format == "csv":
        parser.error("CSV generation is for the demo only")
    try:
        rows = load(args.csv) if args.csv else sample()
        if args.format == "csv":
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            print(buf.getvalue(), end="")
            return
        model = build(rows, args.as_of or NOW, not args.csv)
        if args.format == "json":
            print(json.dumps({**model, "runs": [
                {k: v for k, v in r.items() if k != "svg"} for r in model["runs"]
            ]}, indent=2))
        else:
            print(render(model))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


META = {
    "title": "Recovery stress test",
    "subtitle": "Estimate which services lose recovery headroom when restoration starts late.",
    "chartTitle": "Snapshot age vs. restore time",
    "caption": "X · age / RPO   |   Y · duration / RTO   |   red exceeds either objective",
    "control": "Additional restore delay",
    "explain": "Add the same delay to each passing drill. Failed drills remain unknown. Snapshot age and drill recency stay fixed.",
    "comparison": "Compared with zero delay. The queue also includes failed and overdue drills.",
    "unit": "at risk",
    "notes": "Ratios above 200% are clipped on the chart. Evidence retains the full values. A simulated pass does not demonstrate recoverability.",
    "base": 0,
    "headers": [
        "Service",
        "Age min",
        "RPO",
        "Restore min",
        "RTO"
    ],
    "states": [
        "Failed",
        "Review",
        "Ready"
    ],
    "brand": "Restore Readiness"
}


def sample():
    rng = Random(72)
    data = []
    for i in range(144):
        rpo, rto = rng.choice([(60, 30), (240, 120), (480, 240)])
        data.append(dict(service=f"{['core','api','data','edge'][i%4]}-{i:03}",
                         snapshot=(NOW-timedelta(minutes=int(rpo*rng.uniform(.1, 1.6)))).isoformat(),
                         drill=(NOW-timedelta(days=rng.randint(2, 110))).isoformat(),
                         result="fail" if i%13==0 else "pass",
                         duration_min=str(int(rto*rng.uniform(.25,1.45))),
                         rpo_min=str(rpo), rto_min=str(rto)))
    return data


def scenarios(rows, now):
    runs = []
    for delay in (0, 15, 30, 60, 120):
        records, points = [], []
        fresh = failed = overdue = 0
        for r in rows:
            age = (now-instant(r["snapshot"])).total_seconds()/60
            x = age/int(r["rpo_min"])
            ok = r["result"] == "pass"
            y = (int(r["duration_min"])+delay)/int(r["rto_min"]) if ok else None
            stale = (now-instant(r["drill"])) > timedelta(days=90)
            fresh += x <= 1
            failed += not ok
            overdue += stale
            if ok:
                points.append((x, y, r["service"]))
            rank = 0 if not ok else 1 if x>1 or y>1 or stale else 2
            records.append((rank, [r["service"], round(age, 1), int(r["rpo_min"]),
                                   int(r["duration_min"])+delay if ok else "Unknown", int(r["rto_min"])],
                            dict(drill=r["result"], overdue=stale, snapshot_ratio=x,
                                 restore_ratio=y, added_minutes=delay)))
        chart = [rect(55, 98, 315, 91, "#e0f6f0"), rect(370, 7, 315, 91, "#ffedeb")]
        for j in range(5):
            chart.extend([rect(55+157.5*j, 7, 1, 182, GRID), rect(55, 189-45.5*j, 630, 1, GRID),
                          label(55+157.5*j, 207, f"{j*50}%", "middle"),
                          label(48, 193-45.5*j, f"{j*50}%", "end")])
        for x, y, name in points:
            color = RED if max(x,y)>1 else COLOR
            chart.append(f'<circle cx="{55+315*min(2,x):.2f}" cy="{189-91*min(2,y):.2f}" '
                         f'r="4" fill="{color}" opacity=".75"><title>{escape(name)}</title></circle>')
        n = sum(r[0]<2 for r in records)
        runs.append(finish(f"{delay}m", n, [
            ("Services", len(rows), f"{fresh} within snapshot limit"),
            ("At risk", n, "Any failed policy check"),
            ("Failed drills", failed, "Excluded from scatter"),
            ("Drills overdue", overdue, "Older than 90 days")], records, chart))
    return runs


if __name__ == "__main__":
    main()

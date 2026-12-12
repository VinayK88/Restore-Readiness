# Restore Readiness

Compare backup freshness and restore drill evidence with recovery objectives.

![Minutes beyond snapshot age limit. Synthetic data from the included CSV.](preview.svg)

**Recovery assurance** · Python 3.11+ · Standard library · Offline

## What the sample reveals

**ledger** has a four-hour-old snapshot against a two-hour limit. Its drill failed, so the reported 80 minutes cannot establish a successful restore. **billing** has fresh data but needs five minutes shaved off its restore time.

| Service | Snapshot margin | Restore margin | Drill |
| --- | ---: | ---: | --- |
| billing | +10 min | −5 min | Passed |
| ledger | −120 min | Unknown | Failed |
| portal | 0 min | 0 min | Passed |

A zero margin meets the objective exactly. A passing drill can still violate the time objective.

## Run it locally

```sh
git clone https://github.com/VinayK88/Restore-Readiness.git
cd Restore-Readiness
python3 restore_readiness.py --format html > report.html
```

Open `report.html` locally. Search the queue by service, decision or evidence, expand individual findings and open **Full summary** for the underlying metrics. Filtering leaves the chart unchanged so you can compare a subset with the full snapshot.

## How to read the numbers

Subtract observed minutes from each objective. A negative margin means an overrun. Failed drills have a null restore margin. The chart isolates snapshot overruns and scales to the largest overrun. Check the separate restore and drill evidence even when a bar is zero.

Provide one row per service with its latest successful snapshot, most recent drill time, pass or fail result, elapsed minutes and positive integer objectives. RPO limits data age and RTO limits successful restore duration. Drills older than 90 days require review. Re-test failed restores first. This checks supplied evidence only and does not restore data.

## Analyze your own export

Match the header in [sample.csv](sample.csv). Every field is required. Use timestamps with UTC offsets or Z and set the cutoff to the time of your export.

```csv
service,snapshot,drill,result,duration_min,rpo_min,rto_min
```

```sh
python3 restore_readiness.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

| Exit | Meaning |
| --- | --- |
| 0 | Completed successfully |
| 1 | Review items found with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

Keep real exports and reports private. HTML contains the evidence even when a row is filtered out. The tool only reads supplied records. Verify findings with the responsible team before acting.

## Reproduce the visual

```sh
python3 -m unittest discover -v
python3 restore_readiness.py --format svg > preview.svg
```

The [analysis code](restore_readiness.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.

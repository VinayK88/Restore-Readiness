# Restore Readiness

Estimate which services lose recovery headroom when restoration starts late.

![Snapshot age vs. restore time and sensitivity across five settings](scenario.svg)

[Dashboard build and tests](https://github.com/VinayK88/Restore-Readiness/actions/workflows/tests.yml) · [Analysis](studio.py) · [Scenario tests](test_studio.py) · [CSV format](sample.csv)

## Field example · Check-in service recovery

The check-in API passes its isolated drill. Can the team meet its 45-minute objective when identity and booking services must recover first?

Identity and booking restore in parallel. Check-in starts after the slower prerequisite at minute 25 and completes at **55 minutes**, ten minutes beyond its target. This deterministic exercise turns random variation off.

**Operational decision**  
The continuity lead schedules an integrated drill. Test whether check-in can complete its own restore in 20 minutes or less. Keep the objective open until a timed drill verifies the complete service path. This simulation performs no restore.

**Try the fictional airline case**

```sh
python3 case_study.py --html > case-report.html
```

[Input CSV](case.csv) · [Policy and cutoff](case.json) · [Expected evidence](case-result.json) · [Decision test](test_case.py)

<details>
<summary>Using an operational export</summary>

Join restore drill records with service objectives and latest successful backup timestamps. Map prerequisite service IDs from the dependency register. Use active restore durations that exclude waiting for prerequisites to avoid double counting.

Match the example headers and update the policy cutoff to the export time. Keep sensitive files outside this repository. Run locally with Python 3.11 or later.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > /path/to/result.json
```

The sample snapshot is December 1, 2026 at 12:00 UTC. This is a read-only exercise with fictional records. The script does not connect to enterprise systems or apply changes.

</details>

## Dependency-aware recovery under shared disruption

Among **117 modeled services**, isolated restore times miss their deadlines in **36.00%** of service-trials. With prerequisite waits, the same draws miss **68.08%**. Another **27 services** have failed or blocked evidence.

**Synthetic benchmark** · [Methods](analysis_engine.py) · [Results](metrics.json) · [Verification](test_benchmark.py)

The demo links 144 services in 36 four-service dependency graphs. Across 1,000 paired trials, a 45-minute shared delay occurs with probability 0.12. Each successful drill supplies the median of a lognormal duration with log standard deviation 0.22. Independent branches run in parallel and a dependent starts after its last prerequisite finishes. Inspect each service’s p95 and counts of which dependency finished last.

The trial distribution is illustrative. The model assumes unlimited parallel workers and evaluates RTO only. A failed prerequisite blocks all downstream estimates. The same modeled cohort and draws are used for both rates.

<details>
<summary>Reproduce the comparison or test a different scenario</summary>

Run from the repository root with Python 3.11 or newer.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
python3 -m unittest discover -v
```

Edit the generated JSON to change assumptions or replace the example records. Open **evaluation.html** to filter the underlying evidence. The GitHub Actions demo archive includes both this report and the original interactive dashboard. Only synthetic inputs belong in public artifacts.

</details>

## What happens when responders lose 30 minutes before a restore?

Across 144 services, adding 30 minutes raises the count outside policy from **101 to 124**. The 12 failed drills already counted as risks and have no measured successful restore time.

These results come from a seeded synthetic dataset as of December 1, 2026 at noon UTC. The model runs locally with Python 3.11+ and the standard library.

## Explore the scenarios

```sh
git clone https://github.com/VinayK88/Restore-Readiness.git
cd Restore-Readiness
python3 studio.py > dashboard.html
```

Open **dashboard.html** in a browser. Select a setting under **Additional restore delay**, filter the table by status, then select **Inspect** for the evidence. Export filtered JSON includes all matching pages. The chart and headline numbers always describe the full scenario.

You can also download **Restore-Readiness-demo** from a successful GitHub Actions run while the artifact is available. Extract the archive before opening the dashboard.

### Method and assumptions

Divide snapshot age by RPO and adjusted successful restore time by RTO. Ratios above one exceed the objective. The queue also checks for drill evidence older than 90 days. The added delay models a common response bottleneck. It does not model service dependencies or concurrent recovery contention.

Ratios above 200% are clipped on the chart. Evidence retains the full values. A simulated pass does not demonstrate recoverability.

### Reproduce or replace the dataset

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
python3 -m unittest discover -v
```

For a local export, substitute its filename and actual cutoff. The dashboard embeds evidence for all five settings, even when filters hide rows. Keep real reports private. For large inputs, start with a bounded cohort because the browser loads all scenarios into memory.

---

## Single-snapshot CLI

The smaller [sample.csv](sample.csv) below is a separate worked example for checking individual decisions by hand.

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

### Run the snapshot report

```sh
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

### Reproduce the snapshot visual

```sh
python3 -m unittest discover -v
python3 restore_readiness.py --format svg > preview.svg
```

The [analysis code](restore_readiness.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.

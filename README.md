# Restore Readiness

[![Python checks](https://github.com/VinayK88/Restore-Readiness/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VinayK88/Restore-Readiness/actions/workflows/tests.yml) &nbsp; **Python 3.11+** · Offline CLI · Optional FastAPI service

Test whether a service can meet its recovery deadline when it must wait for other systems to come back online.

[Quick start](#quick-start) · [Dashboard](#interactive-dashboard) · [Benchmark](#synthetic-benchmark) · [Your data](#use-your-own-data) · [API + ML](#api-and-forecasting) · [Reference](#technical-reference)

![Identity and booking restore in parallel. Booking finishes at minute 25, then check-in takes 30 minutes and finishes 10 minutes late.](case-map.svg)

**Run an integrated drill.** Check-in meets its 45-minute recovery time objective (RTO) in isolation. When booking takes 25 minutes, check-in has only 20 minutes left. Test that tighter budget before signing off on readiness.

*Fictional airline case · December 1, 2026 at 12:00 UTC* &nbsp; [Input](case.csv) · [Policy](case.json) · [Evidence](case-result.json)

## Quick start

```sh
git clone https://github.com/VinayK88/Restore-Readiness.git
cd Restore-Readiness
python3 case_study.py --html > case-report.html
python3 studio.py > dashboard.html
```

Open `case-report.html` to inspect the case above or `dashboard.html` to explore a larger synthetic dataset.

**Prefer a ready-made demo?** Open a [successful workflow run](https://github.com/VinayK88/Restore-Readiness/actions/workflows/tests.yml), download `Restore-Readiness-demo` from **Artifacts** and unzip it. The archive also includes the benchmark report and JSON evidence.

## Interactive dashboard

Set **Additional restore delay** to 30 minutes. The number of services outside policy rises from **101 to 124** of 144. The 12 failed drills already count as risks and have no measured successful restore time.

[![Snapshot age vs. restore time and sensitivity across five settings. Synthetic dashboard preview.](scenario.svg)](scenario.svg)

Choose a setting, filter the queue and select **Inspect** to see the evidence. **Export filtered JSON** includes matches from every page. The charts always show the full scenario.

<details>
<summary>How to read the chart and reproduce the dashboard</summary>

The horizontal axis divides snapshot age by the recovery point objective (RPO). The vertical axis divides adjusted restore duration by RTO. Values above 100% exceed the objective. The plot clips values above 200% while the evidence retains them. This dashboard tests added delay independently of the dependency simulation.

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
```

[Scenario model](studio.py) · [Dashboard template](template.html) · [Visual generator](figure.py) · [Scenario tests](test_studio.py)

</details>

## Synthetic benchmark

### How much does waiting for dependencies matter?

| Recovery model | Missed deadlines across modeled service-trials |
| --- | ---: |
| Services restored in isolation | 36.00% |
| Services wait for prerequisites | 68.08% |

The comparison uses the same **117 services** and random draws in both models. Another **27 services** had failed drills or blocked prerequisites and are reported separately.

[Results](metrics.json) · [Algorithm](analysis_engine.py) · [Tests](test_benchmark.py)

<details>
<summary>Method, assumptions and reproduction steps</summary>

The simulation pairs 1,000 trials across 36 four-service graphs. A shared 45-minute delay occurs with probability 0.12. A successful drill supplies the median of a lognormal duration with log standard deviation 0.22. Parallel branches start together. Each dependent waits for its last prerequisite. The evidence identifies that prerequisite and reports the 95th percentile of completion time.

**Limits**  
These are illustrative duration assumptions with unlimited parallel workers. The simulation tests RTO only. The airline case disables randomness to make its timeline reproducible.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
```

Edit `experiment.json` to change the data or assumptions, then rerun the last two commands. Open `evaluation.html` to filter the evidence.

</details>

## API and forecasting

[![Service verification](https://github.com/VinayK88/Restore-Readiness/actions/workflows/service.yml/badge.svg?branch=main)](https://github.com/VinayK88/Restore-Readiness/actions/workflows/service.yml) · [Run with Docker](OPERATIONS.md) · [Example request](example.json) · [Model card](MODEL.md)

**Will a scheduled recovery drill exceed its time objective or fail?** The optional forecasting experiment ranks cases for review. The operational analysis still uses the explicit rules and assumptions described above.

| Synthetic time split | Result |
| --- | ---: |
| Training rows available before cutoff | 479 |
| Held-out records | 120 |
| Constant baseline Brier score | 0.2311 |
| Logistic model Brier score | 0.1681 |
| Positive outcomes among the top 24 | 18 |

Lower Brier scores indicate smaller squared probability errors. The simulation generates outcomes from the input features. These results test the evaluation pipeline and cannot establish performance on real records.

The local service accepts **AWS Backup inventory joined to recovery drills** in a prepared JSON format. It returns the case evidence and keeps aggregate history in PostgreSQL or SQLite. It requires no access to a live vendor account.

## Use your own data

Join the latest successful backup timestamp, latest drill and objectives for each service. Use `pass` or `fail` and positive integer minutes for durations and targets. In the case policy, map each service to its prerequisites. Exclude prerequisite waiting time from individual restore durations to avoid double counting.

```csv
service,snapshot,drill,result,duration_min,rpo_min,rto_min
```

Match [case.csv](case.csv) and adapt [case.json](case.json) to your export. Set `as_of` to the snapshot time. Include a UTC offset or `Z` on every timestamp.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > result.json
```

> [!IMPORTANT]
> Keep real exports and generated reports outside public repositories. HTML reports contain the underlying evidence even when rows are hidden. These tools work on local files and do not change live systems.

## Technical reference

<details>
<summary>Single-snapshot CLI, sample output and exit codes</summary>

The [small sample](sample.csv) is separate from the airline case and the larger dashboard.

![Snapshot report for Restore Readiness](preview.svg)

**ledger** has a four-hour-old snapshot against a two-hour limit. Its drill failed, so the reported 80 minutes cannot establish a successful restore. **billing** has fresh data but exceeded its restore target by five minutes.

| Service | Snapshot margin | Restore margin | Drill |
| --- | ---: | ---: | --- |
| billing | +10 min | −5 min | Passed |
| ledger | −120 min | Unknown | Failed |
| portal | 0 min | 0 min | Passed |

A zero margin meets the objective exactly. A passing drill can still violate the time objective.

A negative margin indicates an overrun. A failed drill has no successful restore margin. Drills older than 90 days need review. The CLI reads evidence and never initiates a restore.

```sh
python3 restore_readiness.py --format html > report.html
python3 restore_readiness.py --format svg > preview.svg
python3 restore_readiness.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

Replace the example cutoff with your snapshot time. The chart shows up to eight groups. JSON includes the full analysis.

| Exit code | Meaning |
| ---: | --- |
| 0 | Completed successfully |
| 1 | Findings present with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

[CLI source](restore_readiness.py) · [Renderer](visuals.py) · [Report tests](test_reports.py)

</details>

<details>
<summary>Verify the case and run the test suite</summary>

```sh
python3 case_study.py | diff - case-result.json
python3 -m unittest discover -v
```

The [workflow](.github/workflows/tests.yml) runs unit tests on Python 3.11 and 3.13. A separate browser job uses Playwright to test the dashboard and package the demo. Playwright is only needed for browser testing.

[Case runner](case_study.py) · [Decision test](test_case.py) · [Benchmark runner](benchmark.py) · [Browser checks](browser_check.py)

</details>

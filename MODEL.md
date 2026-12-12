# Drill failure or overrun prediction

**Will a scheduled recovery drill exceed its time objective or fail?** Use this experiment to evaluate a review queue. The service leaves all enforcement and operational decisions to the reviewer.

## Feature contract

| Input at decision time | Definition |
| --- | --- |
| `prior_duration_pct_rto` | Previous restore duration as a percentage of the objective |
| `prerequisites` | Number of upstream prerequisites |
| `days_since_test` | Elapsed days since prior drill |
| `prior_failures` | Failed drills in the previous year |

Each JSON record contains a unique event `id`, an observation date `observed`, the date the outcome became available `known`, the feature object `x` and a binary outcome `y` (1 for yes, 0 for no). Use ISO calendar dates. Only include values available when the forecast would have been made.

## Evaluation design

1. Sort by observation date. Reserve the last fifth for a future-period test, keeping dates together.
2. Exclude training labels unavailable before the cutoff. In the synthetic run 1 rows are excluded. No test outcomes affect scaling or fitting.
3. Standardize with training statistics. Fit L2-regularized logistic regression with 100 full-batch gradient steps, learning rate 0.35 and penalty 0.015 on slopes.
4. Compare probability error with the constant training prevalence. Rank the test set by probability and assess the top fifth. The candidate uses this same frozen training fit.

### Synthetic holdout · 2025-04-25 onward

| Training | Test | Event rate | Baseline Brier | Model Brier | Precision at 24 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 479 | 120 | 35.0% | 0.2311 | 0.1681 | 75.0% |

### Calibration by nonempty probability band

| Examples | Mean predicted | Observed |
| ---: | ---: | ---: |
| 55 | 8.8% | 14.5% |
| 27 | 29.3% | 33.3% |
| 16 | 48.7% | 50.0% |
| 18 | 67.5% | 77.8% |
| 4 | 82.1% | 75.0% |

Compare predicted and observed rates before interpreting a score as a probability. The simulator deliberately increases the event rate during the final period. The labels come from a stochastic logistic process with the same features the model sees. A good score is expected here. Real deployment needs independent labels, cohort checks, operational cost estimates and a new prospective evaluation.

Include failed drills as adverse outcomes. A favorable probability cannot certify a restore or replace an integrated drill.

## Reproduce

```sh
python3 forecast.py --example > history.json
python3 forecast.py history.json --score '{"prior_duration_pct_rto":70,"prerequisites":4,"days_since_test":60,"prior_failures":2}'
python3 -m unittest test_forecast
```

The prediction includes signed log-odds contributions. Add the intercept and terms, then apply the sigmoid to recover the estimate. Contributions describe the model, not causation. Each run fits from scratch. The CLI accepts 100–10,000 events and requires at least 50 mature training labels spanning both outcomes.

[Estimator](forecast.py) · [Full results](evaluation.json) · [Reproduction tests](test_forecast.py)

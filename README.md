# Restore Readiness

Compare backup freshness and restore drill evidence with recovery objectives.

## Try it

Run inside this folder with Python 3.11 or newer. The default run uses [synthetic records](sample.csv) and a fixed cutoff of noon UTC on December 1, 2026.

```sh
python3 restore_readiness.py
python3 -m unittest discover
python3 restore_readiness.py sample.csv --as-of 2026-12-01T12:00:00Z
```

## Interpret the report

Provide one row per service with its latest successful snapshot, most recent drill time, pass or fail result, elapsed minutes and positive integer objectives. RPO limits data age and RTO limits successful restore duration. Drills older than 90 days require review. Re-test failed restores first. This checks supplied evidence only and does not restore data.

Use the exact CSV header shown below. All fields are required. Include an offset or Z on timestamps. Use a consistent snapshot at the cutoff.

```csv
service,snapshot,drill,result,duration_min,rpo_min,rto_min
```

Reports go to standard output. Add `--fail-on-findings` to return exit code 1 when the queue has entries. Invalid input returns 2. Keep real exports and reports outside the repository.

## Sample result

```json
{
  "services": 3,
  "within_policy": 1,
  "findings": [
    {
      "service": "billing",
      "reasons": [
        "restore exceeded RTO"
      ],
      "snapshot_age_min": 50.0,
      "rpo_min": 60,
      "drill_age_days": 10.0,
      "duration_min": 35,
      "rto_min": 30
    },
    {
      "service": "ledger",
      "reasons": [
        "snapshot older than RPO",
        "failed drill",
        "drill overdue"
      ],
      "snapshot_age_min": 240.0,
      "rpo_min": 120,
      "drill_age_days": 122.0,
      "duration_min": 80,
      "rto_min": 90
    }
  ]
}
```

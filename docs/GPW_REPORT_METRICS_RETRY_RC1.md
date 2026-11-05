# RC1 — GPW report metrics retry fix

## What changes
- A newly detected GPW report still triggers official metrics enrichment immediately.
- A failed/partial enrichment is retried on a later report-watch cycle, no more often than once per hour.
- A successful enrichment is not repeated on empty 15-minute publication checks.
- The retry state is stored in SQLite and survives backend restarts.
- The change is limited to the GPW report watcher; publication detection cadence remains 15 minutes.

## Files
- `app/backend/scheduled_automation.py`
- `tests/test_gpw_report_metrics_retry_rc1.py`

## Apply
This fix is already committed on the dedicated branch:
`fix/gpw-report-metrics-retry-rc1`

Download the branch ZIP:
https://github.com/sapcio2/Inwestor-Source/archive/refs/heads/fix/gpw-report-metrics-retry-rc1.zip

Extract it and inspect the two changed files. To bring the branch into a local clone:

```bash
git fetch origin
git switch -c fix/gpw-report-metrics-retry-rc1 origin/fix/gpw-report-metrics-retry-rc1
```

Run the focused test and then the full regression suite:

```bash
.venv/bin/python -m unittest tests.test_gpw_report_metrics_retry_rc1 -v
.venv/bin/python run_tests.py
```

No merge or commit is made on `rc1-etap-1-dashboard`. Review the local results before deciding whether to merge or cherry-pick. This branch contains its own Git commits; it does not change the base branch.

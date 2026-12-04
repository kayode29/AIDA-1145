# Run instructions

## Requirements
- Python 3.10 or newer (standard library only; no packages or network access).
- Run commands from this lab folder in PowerShell.
- Do not reuse a non-empty output folder. Each attempt must have a new folder.

## Main runs
```powershell
py .\starter.py .\data\manifest_initial.json .\data\events_initial.csv .\data\rates_candidate.csv .\runs\initial
py .\starter.py .\data\manifest_recovered.json .\data\events_recovered.csv .\data\rates_candidate.csv .\runs\recovered_candidate
py .\starter.py .\data\manifest_recovered.json .\data\events_recovered.csv .\data\rates_approved.csv .\runs\recovered_approved
py .\starter.py .\data\manifest_recovered.json .\data\events_recovered.csv .\data\rates_approved.csv .\runs\repeat_approved
```

## Required tests
```powershell
py .\starter.py .\tests\conflict\manifest.json .\tests\conflict\events_conflict.csv .\data\rates_approved.csv .\runs\test_conflict
py .\starter.py .\tests\boundary\manifest.json .\tests\boundary\events_boundary.csv .\tests\boundary\rates_boundary.csv .\runs\test_boundary
```

Each output folder contains `summary.json`, `row_classifications.csv`, and `rate_match_diagnostics.csv`. Passing runs also contain `fact_table.csv`, `regional_report.csv`, and `reconciliations.json`. Held runs must not contain a fact table or regional report.

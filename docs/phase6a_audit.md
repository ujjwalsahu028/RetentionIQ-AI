# Phase 6A audit record

## Verdict

Local synthetic portfolio checks passed on Windows CPython 3.12.10. Public deployment remains on hold. The Git index contained only six PyCharm files during inspection. Application source and documentation were untracked. A checkout of that index alone is insufficient. No files were staged or committed by the audit. Review the source selection and remove IDE files from the proposed publication separately before release.

## Coverage

The initial suite passed 38 tests. Intermediate failures included a date parsing warning in a new assertion, a segmentation document read relative to the artifact root and an omitted cutoff import during the fix. Explicit date parsing, the source-relative documentation path and the restored cutoff import resolved them. The final suite passed 46 tests with warnings treated as errors in both the original environment (42.08 s) and fresh build environment (53.05 s). There were zero failures or skips on both final runs.

- Rebuilt all five phases twice into isolated output directories, including once in a new virtual environment. Compared all 13 Phase 1 CSV hashes, quality reports, validation and test JSON, model scores, permutation results, customer decisions, selections, comparison and sensitivity reports. Model bytes and version labels differed as expected. Predictions and measured economics matched.
- Confirmed all nine database counts, foreign keys, SQLite integrity, 50,000 profiles, 24 SQL months and SGD 10,119,989.10 cash. For all 24 combinations of region and plan including All, checked 24 monthly populations, exits, MRR and cash and the ten opening-based breakdowns. December recorded 839 losses from 34,476 opening subscribers, 33,637 active, 2.43% churn, 97.57% retention, SGD 564,486.30 MRR and SGD 16.64 ARPU.
- Checked all 82,838 supervised snapshots, separate customer groups, temporal boundaries and future-record perturbation, including later ticket resolution. Replayed the trusted classifier and verified the ordered 23-feature schema, validation and test metrics, December scores and per-customer linear SHAP values. Test AP 0.03936, ROC AUC 0.56958, Brier 0.023458. The November 30 test covers through December 30. December 31 scoring covers through January 30, 2026 and has no observed outcomes.
- Reconciled estimated one-month exposure of SGD 14,275.27. Independently checked discounted margin with the geometric series, all five cost and effect rules, rankings, eligibility, all scenario baselines, no duplicate offers, positive benefit and budget limits. The default mixed run selected 1,851 unique customers for SGD 999.95. The hypothetical 12-month retained contribution was SGD 3,378.54, net SGD 2,378.59. Effects are assumptions. A fixed portfolio with zero response loses the spend.
- Inspected the 11 screens in headless Edge at 1366 and 390 pixels. Reviewed screenshots, checked expected chart counts and widths, navigation, table presence, 13 nonempty downloads, live model replay and page widths. No page overflow or clipped metric cards were detected. Data grids scroll horizontally on phones. Fixed the CLV currency text that rendered as math, clarified historical amount buckets, formatted currency columns, and changed long categories to horizontal bars. AppTest exercised filters, missing data, empty selections and zero budget. Physical phones, all possible filter permutations in the browser and other browser engines were not tested.
- A separate AppTest smoke run changed the working directory and used only the 20 runtime files and pinned manifest. All 11 screens loaded. Editing a copied evaluation JSON caused the app to reject that release. A cached file signature now covers runtime inputs by path, size and modification time. Pinned manifest checks run when that signature changes. A read-only deployment mount is still required.
- The browser run measured 9.03 seconds to the first metric, 1.93 seconds to Customer 360, 3.57 seconds to the optimizer, 23.09 seconds including full model replay and 18.14 seconds for the first quality report. Report and replay checks scan the warehouse and are cached. These timings include browser wait time and concurrent local testing. They are not load-test guarantees.
- Checked ignored paths and scanned the working source and index candidates for common literal secret patterns. No match was found. Added exclusions for Streamlit secrets, environment variants, key files and model files. This does not certify all history or externally managed credentials. No public data was fetched during the audit. Collector behavior was covered by mocks.

## Reproduction record

The following PowerShell commands cover the application, test and release runs. The build and original-environment audit used the existing project root. The explicit build output directories now exist. Use fresh names for new releases. The [runbook](deployment_readiness.md) explains how to provide the new build pins.

```powershell
git status --short --untracked-files=all
git ls-files
git diff --check
git check-ignore .streamlit/secrets.toml .env.local .venv-audit/Scripts/python.exe data/ml/pipeline.skops data/synthetic.sqlite
.\.venv312\Scripts\python.exe --version
.\.venv312\Scripts\python.exe -m pip check
.\.venv312\Scripts\python.exe -m pip install --no-index --dry-run -r requirements-xgb.txt
.\.venv312\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv312\Scripts\python.exe -m retentioniq.generate --output data/audit6
.\.venv312\Scripts\python.exe -m retentioniq.analytics --source data/audit6/synthetic.sqlite --output data/audit6/analytics
.\.venv312\Scripts\python.exe -c "from pathlib import Path; from retentioniq.train import run;run(Path('data/audit6'))"
.\.venv312\Scripts\python.exe -c "from pathlib import Path; from retentioniq.decisions import run; from retentioniq.dashboard_data import build_cube; p=Path('data/audit6');run(p,p/'decisions');build_cube(p)"
.\.venv312\Scripts\python.exe -m retentioniq.release
.\.venv312\Scripts\python.exe -m pytest tests/test_audit.py -q -W error --tb=short
python -m venv .venv-audit
.\.venv-audit\Scripts\python.exe -m pip install --only-binary=:all: --no-compile -q -r requirements-xgb.txt
.\.venv-audit\Scripts\python.exe -m pip check
.\.venv-audit\Scripts\python.exe -m retentioniq.release --build --root data/release6a
$env:RETENTIONIQ_DATA="data/release6a"
$env:RETENTIONIQ_MODEL_SHA256="939d6c09c4df3a542ef047298df84aae4525b6ec2622e634f432dce1d676609a"
$env:RETENTIONIQ_MANIFEST_SHA256="0cf2fd54583c8b59a4f8a783a041e47eb2d852c76afbb9491b027e61e1eaded9"
.\.venv-audit\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv-audit\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

The fingerprints above refer only to the audited local build. In another terminal the final browser and health checks used

```powershell
.\.venv312\Scripts\python.exe scripts/browser_audit.py
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8501/_stcore/health).Content
```

Intermediate troubleshooting used the same Streamlit command on port 8503 and scripts/browser_audit.py --port 8503. That instance was stopped. The final instance listens only on loopback.

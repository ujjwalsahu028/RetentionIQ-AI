# Phase 5 validation

Local checks used the default synthetic portfolio on Windows and CPython 3.12. The original 32 tests passed before dashboard implementation. After integration, python -m pytest -q -W error passed 38 tests with zero failures or skips. pip check reported no broken requirements.

## Evidence

- All 13 Phase 1 CSV fingerprints matched quality.json and the matching Parquet files were present. SQLite integrity, foreign keys and nine source counts passed. Customer status and fee matched across 50,000 profiles.
- All 24 dashboard months matched the Phase 2 KPI export for the displayed measures. Tests additionally checked East and Pro filters and a historical cutoff. December ended with 33,637 active accounts, 839 losses among 34,476 opening accounts, 2.43% churn, 97.57% retention, SGD 564,486.30 MRR and SGD 16.64 ARPU.
- The verified model replay matched all active scores. The SHAP reconstruction and band checks passed. On 6,932 held-out predictions, AP 0.03936, ROC AUC 0.56958 and Brier 0.023458 were recomputed. There were 934 high-risk active accounts.
- Phase 4 exposure reconciled to SGD 14,275.27. Default simulation matched 1,851 unique recipients and SGD 2,378.59 hypothetical net benefit on SGD 999.95 spend. These are scenario results.
- AppTest exercised all eleven pages with artifacts present, the no-opening-month state, a zero budget and the report library. Additional tests cover CSV safety, missing sources, filtering and reconciliation. Data-dependent tests are conditional when ignored local artifacts are absent.
- Headless Edge verified the live model replay action, monthly CSV download, campaign screen and overview. At 1440 and 390 pixels the overview displayed all eight cards and document width matched viewport width. This was desktop browser emulation. Physical devices and all browsers were not tested.

## Performance observations

One local Edge run measured 11.71 seconds to the first overview chart and 1.06 seconds to return to the populated overview. The model screen including replay took 22.41 seconds, reporting including integrity checks and a download took 5.76 seconds, and the optimizer took 1.48 seconds to render recommendations. These are individual wall-clock observations, not service guarantees.

The initial browser check caught an ambiguous pandas boolean when validating multiple segment columns. Reducing across all cells and restarting the development server resolved it. The local health endpoint returned ok. No remote deployment or push was performed.

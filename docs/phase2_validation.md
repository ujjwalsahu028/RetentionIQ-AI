# Phase 2 validation

Local verification used the synthetic January 2024 through December 2025 warehouse. SQLite integrity returned ok and foreign-key checks returned no violations. Nine base table counts matched raw Parquet metadata. All nine pre-existing tests passed before development. The final run of python -m pytest -q -W error passed 16 tests with zero failures.

| Output | Rows |
|---|---:|
| monthly_kpis | 24 |
| customer_360 | 50,000 |
| customer_segments | 33,637 |
| churn_breakdowns | 673 |
| cohort_retention | 76 |
| cohort_matrix | 19 |
| revenue | 360 |
| acquisitions | 76 |

The exported monthly series matched 17 shared fields in the Phase 1 KPI Parquet file, including the month key and ARPC renamed ARPU. Each of the ten churn dimensions reconciled to the opening counts and losses by month. Profiles had 50,000 distinct IDs. Segment IDs matched closing active customers. Total cash matched across monthly, customer and plan-region reports at SGD 10,119,989.10.

All 68 observable cohort milestones matched Phase 1 survivor counts. Eight incomplete milestones were blank. Tests on smaller simulated data covered time filters, removal of future events, overlapping rule flags, revenue retention, absent groups, empty history and zero remaining subscribers.

The [business summary](business_insights.md) is a copy of the default run. Refreshing the CLI writes new findings to the output directory only. No live customer data, ML training or causal inference was used.

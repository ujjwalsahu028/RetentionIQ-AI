# Phase 1 validation

Local run on December 16, 2026 using Python 3.12, seed 42 and January 2024 through December 2025. The 250-customer trial produced 3,004 billing rows and 86 cancellations. The full run produced the following synthetic records.

| Table | Rows |
|---|---:|
| customers | 50,000 |
| subscriptions | 50,000 |
| plans | 3 |
| billing | 604,931 |
| payments | 627,717 |
| usage_events | 604,931 |
| interruptions | 23,385 |
| support_tickets | 81,557 |
| cancellations | 16,363 |

SQLite integrity and foreign-key checks passed. The pipeline checked loaded table counts, event chronology, invoices, customer status and eligible labels. SQL matched independent pandas calculations for 24 monthly rows and 285 cohort-month retention values.

## December 2025

Of 34,476 opening subscribers, 839 cancelled and 33,637 remained active. Monthly churn was 2.4336% and retention was 97.5664%. The cumulative cancellation share across all signup dates was 16,363 / 50,000 or 32.726%. Exposure varies by cohort.

Closing MRR was SGD 564,486.30. Cash collected was SGD 573,851.90 or SGD 16.64 per customer served. Mean closing tenure was 434.46 days. Of 35,795 payment attempts, 1,614 declined (4.51%). The 4,626 tickets represented 13.42 contacts per 100 served.

## Prediction snapshots

| Cutoff | Eligible | Subsequent 30-day cancellations |
|---|---:|---:|
| 2025-09-30 | 36,234 | 837 |
| 2025-10-31 | 35,346 | 870 |
| 2025-11-30 | 34,476 | 798 |

The last label window excludes December 31. Its 798 positives differ from the 839 calendar-month exits by 41. Historical rows can refer to the same subscriber across cutoffs.

## Automated checks

Local pytest with warnings treated as errors passed 9 tests with 0 failures. Tests cover small and single-customer builds, invalid periods, equal and different seeds, data integrity, KPI and export checks, feature invariance under future edits, 30-day boundaries and mocked collection outcomes. Remote CI was not run.

Two full 50,000-customer runs produced identical quality reports and matching SHA-256 hashes for all 13 CSV exports.

# Phase 4 validation

The local preflight passed all 21 earlier tests. SQLite integrity and foreign keys passed. The 50,000 customer statuses and fees matched Phase 2. Subscription count was 50,000. Recomputing the December 31 model features and loading the previously fingerprinted pipeline reproduced 33,637 scores within numerical tolerance. Phase 4 uses the original 30-day horizon and a separate discounted margin scenario.

The full suite passed 32 tests with warnings treated as errors. Tests cover exposure, discounted cash flow timing, invalid scores, currency units, duplicate IDs, date boundaries, budget limits, nonpositive exclusions, repeated allocation, small-instance enumeration and adverse fixed-portfolio outcomes. The older tests also perturb future events to check cutoff invariance.

## Default synthetic run

Active MRR was SGD 564,486.30. Exposure was SGD 14,275.27. Plan, region, value and risk breakdowns each reconciled to the total. The 333 high-risk, high-forward-value customers contributed SGD 813.47. The seven Phase 2 flags overlap.

| Strategy | Targets | Spend SGD | Expected prevented exits | Net SGD |
|---|---:|---:|---:|---:|
| No action | 0 | 0 | 0 | 0 |
| Loyalty | 800 | 1000.00 | 6.76 | 836.58 |
| Discount | 444 | 999.00 | 9.08 | 1539.54 |
| Support | 666 | 999.00 | 9.70 | 1647.17 |
| Payment | 2049 | 307.35 | 7.81 | 707.86 |
| Engagement | 1394 | 418.20 | 9.10 | 562.80 |
| Risk first | 872 | 999.90 | 12.09 | 1391.56 |
| Mixed | 1851 | 999.95 | 15.32 | 2378.59 |

All selected IDs were unique and every selected net benefit was positive. Allocation totals matched the recommendations. The mixed solution had an upper-bound gap of 6.493 cents or less. Its modeled retained margin was SGD 3,378.54. The optimization bound does not account for uncertain intervention assumptions.

With the same recipients and spending, net ranged from minus SGD 999.95 at no effect to SGD 4,067.86 at 1.5 times the assumed effect. At half effect the scenario yielded SGD 689.32. Reoptimizing at zero effect selected nobody. A separate zero-budget run spent nothing. East, Pro, service_issue and high risk together matched 43 customers. Under SGD 50 the filtered mixed allocation selected 42 for SGD 48.90.

No customers were contacted. Neither causal effects nor realized January outcomes are available. These results validate arithmetic and integration only.

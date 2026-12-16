# Churn features

[Feature SQL](../retentioniq/ml_features.py) uses local month-end cutoffs. The warehouse has monthly usage totals, so the trailing windows are calendar months including the cutoff month. They approximate 30, 60 and 90 days. Partial histories use observed months only. The outcome always spans exactly 30 days.

| Inputs | Calculation |
|---|---|
| plan, contract, channel, method, region | Fixed plan name, term, acquisition channel, payment method and region |
| fee_cents, auto_renew | Fixed monthly SGD cents and renewal preference |
| tenure_days | Inclusive calendar days since signup |
| months_observed | Number of served months among the last three |
| days_1m, days_2m, days_3m | Current active days and mean monthly active days over two and three months |
| days_change | Current active days minus prior month, missing without prior service |
| logins_1m, minutes_1m | Current month's logins and usage minutes |
| failures_1m, failures_3m | Declined attempts in latest month and trailing three months |
| reliability | Successful attempts divided by attempts over three months, including retries |
| tickets_3m, complaints_3m | Ticket count and count with severity 3 over three months. Severity is a complaint proxy |
| satisfaction | Mean of ticket ratings at contact over three months. Missing when unrated |
| unresolved_1m | Ticket opened in latest month and still unresolved at cutoff |
| outage_minutes_3m | Sum of interruption durations over three months |

Payment attempts are aggregated before joining monthly events. Failed attempts, tickets and outages without events count as zero. Customer identity and cutoff are audit keys. Historical or future cancellation attributes, end-of-study status, future payment history and labels never enter the feature allowlist. The eligibility query uses only exits through close. All inputs assume immediate reporting and fixed contracts.

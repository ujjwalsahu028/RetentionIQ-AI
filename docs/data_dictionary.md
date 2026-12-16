# RetentionIQ data dictionary

All data is synthetic. See docs/data_architecture.md for units and null semantics.

## customers

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| alias | TEXT | - |
| signup_date | TEXT | - |
| region | TEXT | - |
| age_group | TEXT | - |
| channel | TEXT | - |

## plans

| Field | SQLite type | Key position |
|---|---|---|
| plan_id | INTEGER | 1 |
| name | TEXT | - |
| fee_cents | INTEGER | - |

## subscriptions

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| plan_id | INTEGER | - |
| contract | TEXT | - |
| auto_renew | INTEGER | - |
| method | TEXT | - |

## billing

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | 2 |

## payments

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | 2 |
| attempt | INTEGER | 3 |
| payment_date | TEXT | - |
| paid_cents | INTEGER | - |

## interruptions

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | 2 |
| event_date | TEXT | - |
| outage_minutes | INTEGER | - |

## support_tickets

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | 2 |
| created_date | TEXT | - |
| resolved_date | TEXT | - |
| category | TEXT | - |
| severity | INTEGER | - |
| satisfaction | INTEGER | - |

## usage_events

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | 2 |
| event_date | TEXT | - |
| active_days | INTEGER | - |
| logins | INTEGER | - |
| minutes | INTEGER | - |

## cancellations

| Field | SQLite type | Key position |
|---|---|---|
| customer_id | INTEGER | 1 |
| month | TEXT | - |
| cancelled | TEXT | - |
| reason | TEXT | - |

## customer_360

customer_id, alias, signup_date, region, age_group, channel, contract, auto_renew, method, plan, fee_cents, end_date, status

## snapshots

cutoff, customer_id, region, age_group, channel, contract, auto_renew, method, plan, fee_cents, tenure_days, active_days, logins, minutes, outage_minutes, ticket, satisfaction, unresolved, failed_attempts, churn_30d

## monthly_kpis

month, served, opening, lost, active, mrr_cents, tenure_days, cash_cents, failures, attempts, tickets, exits, churned, customers, churn_rate, retention, arpc_cents, failure_rate, ticket_frequency

## cohort_retention

signup_date, month, n, retained, retention

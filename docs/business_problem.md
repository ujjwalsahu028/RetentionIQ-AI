# Business problem and KPI contract

RetentionIQ simulates a Singapore digital subscription service. Finance needs to separate changes in the subscriber base from collection failures. Acquisition managers need comparable signup cohorts. Support managers need to know whether service interruptions coincide with departures. These are descriptive questions. A successful retry is observable, but the number of cancellations a campaign would prevent requires separate evidence.

[SQL definitions](../retentioniq/kpis.sql) use calendar months. Dates are local service dates. A customer is served if present for any part of the month. Opening means active at the previous close. Closing excludes all effective cancellations through month-end. All rates are fractions. Zero denominators return SQL NULL.

| Monthly output | Definition |
|---|---|
| customers | Cumulative signups through close |
| active | Subscribers still active at close |
| churned | Cumulative cancellations through close |
| exits | All cancellations in this month including new signups |
| lost | Cancellations among the opening population |
| churn_rate | Lost divided by opening. A signup lost in the same month never enters this denominator |
| retention | Opening survivors divided by opening |
| mrr_cents | Sum of contractual monthly fees among closing subscribers |
| cash_cents | Collected cash for the month, including retries |
| arpc_cents | Monthly cash divided by customers served, including unpaid accounts |
| tenure_days | Mean inclusive calendar days from signup to month-end among closing subscribers |
| failure_rate | Declined attempts divided by all attempts, including retries |
| ticket_frequency | Tickets opened per customer served |
| cohort_retention.retention | Surviving members at close divided by original signup-month population, including customers lost in the signup month |

Compare cohorts at equal months since signup. MRR is a run rate. Cash is a collection measure and excludes refunds and taxes by design. No forecast or causal lift estimate is produced.

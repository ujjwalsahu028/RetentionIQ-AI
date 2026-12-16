# Analytics KPI definitions

The [Phase 1 definitions](business_problem.md) apply. Amounts use SGD cents. Fractions range from zero to one. Undefined rates are blank.

- Monthly opening includes subscribers served who signed up before the month. Lost counts their effective cancellations. Churn is lost/opening, retention is one minus churn. New signups that cancel immediately contribute to exits and cumulative churned only. Customers counts cumulative signups. Active equals served less exits.
- Acquired counts signups. Acquisition change is the absolute difference from the preceding month. Historical cancellation share is cumulative churned/customers. The separate [30-day labels](churn_definition.md) never enter this mart.
- ARPU is monthly cash/served including unpaid users. Closing MRR sums recurring fees for survivors. Cancelled MRR sums the monthly fees of all exits, including new signups. This describes removed run rate. It cannot measure future cash that would have been received.
- Failure rate counts zero-value attempts over all attempts. Recovered counts invoices paid after a decline. Unpaid counts invoices with zero cash. Revenue ranks compare plan-region cells within each month by cash, with equal ranks for ties.
- Churn categories use opening tenure in days, static profile fields, prior-month active days (low below 8, high at least 20), prior-month interruption or decline, and ticket count over up to three preceding served months. A short history has fewer months of exposure. Support frequency in the breakdown is current tickets per opening subscriber. Ranks compare churn within each dimension and month. Small groups can produce unstable rankings.

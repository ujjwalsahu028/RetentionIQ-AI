# Analytics architecture

Run python -m retentioniq.analytics after refreshing Phase 1. The source opens read-only. Each refresh builds temporary SQLite tables in memory and exports CSV files and insights.md under data/analytics. One refresh covers one selection. Use separate output directories for different selections. Publication replaces files individually. Avoid concurrent readers during refresh.

[Source SQL](../retentioniq/mart.sql) groups payment attempts to customer and month, then joins billing, usage, optional tickets, interruptions and cancellations on both keys. Customer and contract attributes are immutable in Phase 1. The fact index enforces uniqueness. A missing usage or payment history triggers reconciliation failure. SQLite window functions compute prior behavior. [Mart SQL](../retentioniq/analytics.sql) aggregates this fact. [Python](../retentioniq/analytics.py) binds filters, generates the dimension query from a fixed list, pivots retention and writes summaries.

| CSV | Grain and logical key |
|---|---|
| monthly_kpis | Calendar month from first observed service, including subsequent empty months |
| acquisitions | Month and channel with signups, absent combinations have zero acquisitions |
| customer_360 | Customer ID at the analysis cutoff |
| customer_segments | Active customer ID at cutoff |
| churn_breakdowns | Month, dimension and category among opening customers |
| cohort_retention | Signup date and month offset h |
| cohort_matrix | Signup date with four retention fractions |
| revenue | Month, plan and region with service |

Never sum across breakdown dimensions. Each repeats the same opening population. Aggregate cash and customer counts before recalculating rates. Join segment flags to profiles by customer ID within one refresh. Use the original payments table for dated attempts.

The reports function returns a dictionary of pandas DataFrames. Dates use ISO strings. The default end is the close of the latest billing month. Supply a month-end as_of and a first-of-month start. The start filter affects monthly flows and cohort signup dates. Customer histories and cumulative totals retain earlier records. Region and plan filter the population before calculations. Unmatched filters yield empty frames. The mart assumes valid Phase 1 monthly dates and complete observation through the last billing month.

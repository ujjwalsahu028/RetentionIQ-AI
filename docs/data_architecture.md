# Data architecture

The CLI calls [simulation](../retentioniq/simulation.py), creates a new [SQLite schema](../retentioniq/schema.sql) in a temporary directory, loads typed tables, installs analytical views, builds snapshots and compares SQL with pandas before replacing individual artifacts. Use one writer and avoid reading during publication. An interrupted publication can leave mixed files. Regenerate to recover. The simulator holds data in memory.

## Relationships and units

- customers has one synthetic alias per customer_id. Aliases may repeat. signup_date is also the subscription start. Region and age_group are categorical. Channel is the acquisition source.
- subscriptions uses customer_id as a shared primary key for one contract per customer. The contract, payment method and automatic renewal preference are static. plans maps plan_id to name and fee_cents in SGD cents.
- billing keys identify one service month per customer. month always denotes the first day. payments adds attempt number to this key. A zero payment means declined and a positive payment means the full fee was collected. invoices aggregates retries before analytical joins.
- usage_events summarizes the month through event_date, the last service day. active_days counts distinct days used. logins and minutes are totals. interruptions records one optional incident with duration in minutes.
- support_tickets contains up to one contact per customer-month. Severity ranges from 1 to 3 with 3 highest. Satisfaction is a simulated ticket rating from 1 to 5 with 5 best. A null resolved_date means unresolved.
- cancellations has one terminal event per departing subscriber. customer_360 adds plan and contract details to profiles. Its end_date is null for active customers at study close. This view contains final outcomes and is unsuitable as historical prediction input.
- snapshots contains one eligible customer per cutoff. A missing satisfaction means no current-month rating. Missing incidents map to zero minutes. See [label rules](churn_definition.md) and [KPI definitions](business_problem.md).

The raw folder mirrors the nine SQLite tables. Processed files contain the analytical views and snapshots. CSV is for inspection and Parquet preserves types. External market records are independent of customer IDs.

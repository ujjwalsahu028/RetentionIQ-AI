# Churn and the observation boundary

A cutoff is the close of a calendar month. Include signups on or before that date that have no cancellation through that date. Use the last three month-ends with 30 fully observed subsequent days. The default cutoffs are September 30, October 31 and November 30, 2025.

The binary churn_30d target is 1 exactly when the effective cancellation date is strictly after the cutoff and no later than cutoff plus 30 calendar days. Both involuntary and voluntary departures count. For October 31, November 30 counts and December 1 does not.

[Snapshot SQL](../retentioniq/features.py) reads immutable signup and contract attributes, inclusive tenure, current-month usage, outage minutes and support indicators, and cumulative failed attempts through close. Ratings are recorded at contact. Labels are attached in a separate step. Exclude customer_id, cutoff and churn_30d from predictor columns. The complete customer_360 and raw event files include future outcomes.

The simulator assumes immediate reporting. Future experiments should split by time, keep label windows fully observed, and account for repeated customers. Scheduled event dates and monthly aggregation constrain generalization to daily decisions.

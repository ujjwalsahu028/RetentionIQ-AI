# Overlapping customer segments

Flags apply to active customers at cutoff. Each rule uses the full available history. Group sizes can exceed the active base when added. These are descriptive rules without predictive validation.

| Flag | Rule |
|---|---|
| new_customer | At most 90 inclusive tenure days |
| loyal | At least 365 days, at least 8 average active days per month and no failed attempts |
| high_value | At least SGD 300 in historical collections |
| low_engagement | Fewer than 8 average active days per served month |
| payment_risk | At least 2 failed attempts, including recovered declines |
| service_issue | At least one severity 3 ticket or at least 0.25 tickets per served month |
| annual_contract | Annual term with monthly billing |

Customer 360 engagement is medium from 8 to below 20 average days and high from 20. Monthly churn comparisons use prior behavior at opening. Applying closing flags to previous churn would exclude customers who already left.

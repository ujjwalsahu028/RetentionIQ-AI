# Hypothetical retention strategy

[Scenario settings](../retentioniq/decision.json) are illustrative, with contact and discount amounts in integer SGD cents. Copy the JSON and pass --config to change the budget, future value or campaigns. The segment must be all or a Phase 2 flag. Each effect is a relative reduction in 30-day risk assumed for everyone eligible for that action.

| Campaign | Eligible | Contact SGD | Reward or discount SGD | Effect |
|---|---|---:|---:|---:|
| loyalty | loyal | 0.25 | 1.00 | 20% |
| discount | all | 0.25 | 2.00 | 35% |
| support | service_issue | 1.50 | 0 | 30% |
| payment | payment_risk | 0.15 | 0 | 15% |
| engagement | low_engagement | 0.30 | 0 | 18% |

Every targeted customer incurs full contact and incentive costs immediately. Expected prevented exits equal score times effect. Retained contribution equals prevented exits times discounted conditional margin. Net benefit subtracts costs. ROI divides net by spend and is undefined at zero spend. Prevented exits are fractional expectations. The retained margin covers up to 12 months, whereas exposure measures one month.

customers.csv ranks the best positive standalone offer per customer. Blank ranks mean no positive offer. recommendations.csv contains the actual mixed selection ordered by incremental net benefit. Its campaign can differ from best_offer because of the budget. Each row includes score, margin, assumed effect, both costs, net and up to three positive Phase 3 model contributions in log-odds. Those contributions describe risk associations. They provide no evidence of intervention response.

Sensitivity multiplies all effects by 0, 0.5, 1 and 1.5, capped at 100%. Reoptimization uses half, base and double budgets. Fixed-portfolio rows keep the original recipients, actions and spending even when effects disappoint. Before real use, estimate incremental retention with randomized control groups and measure realized costs and margin.

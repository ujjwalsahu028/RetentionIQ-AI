# Customer value scenarios

Historical cash (value_cents), monthly average cash (avg_monthly_cents) and inclusive tenure days come from Phase 2 for active customers only. Its earlier gross scenario field is excluded from this calculation.

The forward value is discounted contribution conditional on securing the next renewal. For monthly fee F, contribution margin m, annual effective discount rate r, conditional monthly continuation s and horizon H, calculate

    future_margin = F * m * sum(s^(t-1) / (1+r)^(t/12), t=1..H)

Defaults are 70% margin, 8% annual discount, 97.5% continuation and 12 months. Month one is included in full before discounting. There is no terminal value. The common survival assumption is independent of the churn classifier. The scenario assumes unchanged plans and full payment while subscribed. Historical gross receipts and prospective margin are kept separate.

Forward bands are low below SGD 100, medium from SGD 100 to below SGD 200, high from SGD 200. Under the defaults these bands track the three fixed plan prices exactly. The Phase 2 high_value flag instead uses SGD 300 in historical collections. Customers can qualify under either definition. This scenario is not validated predictive CLV.

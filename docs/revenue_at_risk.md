# Revenue at risk

The synthetic portfolio closes on December 31, 2025. The score horizon covers January 1 through January 30, 2026 inclusive. Exposure assigns one full monthly fee to each modeled exit regardless of the exit day. It is a recurring revenue scenario, not a prediction of January invoices, prorated refunds or realized losses.

For each active customer multiply current_mrr_cents by churn_probability. Sum once per unique customer. Monetary exports are SGD cents. Costs and budgets use integers. Expected values retain fractional cents until display.

The [input checks](../retentioniq/value.py) require matching Phase 2 active profiles and segment IDs, Phase 3 model version, score bands, dates and SHAP reconstruction. The pipeline reads only cutoff outputs and excludes end-of-study outcomes after that date. Regenerate the default unfiltered upstream outputs before refresh.

The exposure report has independent breakdowns by plan, region, score band and discounted value band. Each reconciles to the population. Phase 2 segment flags overlap. Never add segment totals or sum across dimensions. The intersection isolates high risk and high forward value.

The selected logistic regression has test ROC AUC 0.570 and no separate calibration fit. Its bottom test decile averaged 1.08% predicted versus 2.02% observed. The top averaged 4.82% versus 4.61%. Financial estimates inherit this uncertainty.

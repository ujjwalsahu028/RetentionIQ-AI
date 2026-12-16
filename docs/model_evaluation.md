# Model evaluation on synthetic data

The validation cohort contained 172 positives in 7,234 accounts. Average precision (AP) summarizes the precision-recall curve using increments in recall. Each model's operating point maximizes validation F1. The primary ranking metric was AP, fixed before test evaluation.

| Candidate | AP | ROC AUC | Brier | F1 |
|---|---:|---:|---:|---:|
| Training prior | 0.02378 | 0.5000 | 0.023214 | 0.0464 |
| Logistic regression | 0.03102 | 0.5710 | 0.023208 | 0.0623 |
| Random forest | 0.03023 | 0.5629 | 0.023210 | 0.0662 |
| Histogram gradient boosting | 0.02851 | 0.5571 | 0.023239 | 0.0592 |
| XGBoost | 0.02959 | 0.5622 | 0.023216 | 0.0656 |

Logistic regression led on AP. The small validation differences provide limited evidence of a stable ordering. The forest had higher F1 at its own threshold.

## Frozen test evaluation

The November 30, 2025 cutoff had 167 cancellations among 6,932 eligible held-out customers through December 30. The logistic threshold was 0.03229748930558605. The baseline assigns the training prior to everyone, so its F1-maximizing rule flags everyone.

| Measure | Logistic | Training prior |
|---|---:|---:|
| AP | 0.03936 | 0.02409 |
| ROC AUC | 0.56958 | 0.50000 |
| Precision | 3.44% | 2.41% |
| Recall | 27.54% | 100% |
| F1 | 0.06109 | 0.04705 |
| Brier score | 0.023458 | 0.023512 |
| Mean estimated risk | 2.44% | 2.53% |

| Actual | Predicted stay | Predicted churn |
|---|---:|---:|
| Stay | 5,472 | 1,293 |
| Churn | 121 | 46 |

Sorting by descending risk and rounding K upward, 20 of the top 347 (5%) churned, yielding 5.76% precision and 2.39 times population prevalence. The top 694 (10%) contained 32 cancellations, yielding 4.61% precision and 1.91 times prevalence. Equal scores keep input order. The prior has no ranking power, so its realized top-K results reflect tie order.

The top score decile averaged 4.82% predicted versus 4.61% observed. The next decile averaged 3.50% versus 2.45%. Inspect calibration.csv for all bins. There is no separate calibration fit. The small Brier improvement, weak discrimination and many false positives limit practical use. One synthetic test date cannot establish real-world performance, intervention benefit or return on spending.

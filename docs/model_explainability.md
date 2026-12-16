# Explaining the synthetic churn model

Validation permutation importance measures the decrease in average precision after shuffling one original column five times. The largest mean decreases were plan (0.00195), channel (0.00103) and contract (0.00069). Their repeat standard deviations were 0.00183, 0.00140 and 0.00100. Rankings are noisy. Related features such as plan and fee may substitute for each other, and shuffling can produce unrealistic combinations.

The logistic.csv coefficients are in log-odds units after preprocessing. Numeric effects are per training standard deviation. Compare category coefficients within the same field because all indicator levels are retained. Regularization and correlations limit interpretations of individual coefficients.

## Individual estimates

[Linear SHAP](../retentioniq/linear_explanation.py) computes the exact interventional Shapley decomposition of the logistic linear predictor. For each transformed column multiply its coefficient by the difference between its observed value and training mean. Sum indicator contributions within each original field. Add these values to the mean training logit and apply the sigmoid to recover the score. The implementation checks this identity for every scored customer. The reference weights training snapshots equally. It does not model dependence between inputs.

For fictional customer 21828 on December 31, the score was 11.86%. Relative to the training reference, plan contributed +0.427 log-odds units, renewal preference +0.286, satisfaction +0.280 and monthly fee -0.129. These are additive on the logit scale only. They describe the fitted calculation and cannot establish why a person would leave.

The local.csv file also contrasts each of the 25 highest scores against replacing one feature with its training median or mode. These probability differences do not add up. They should not be interpreted as effects of changing the customer's contract or experience.

"""Exact interventional Shapley values in log-odds for linear logits."""
import numpy as np
import pandas as pd
from scipy.special import expit

from .ml_features import CATEGORIES, FEATURES, NUMERIC


def linear_shap(pipe, background, rows):
    prep, model = pipe[0], pipe[-1]
    reference = prep.transform(background[FEATURES]).mean(axis=0)
    beta = model.coef_[0]
    base = float(model.intercept_[0]+reference@beta)
    terms = (prep.transform(rows[FEATURES])-reference)*beta
    out = rows[["customer_id","cutoff"]].copy()
    out["base_logit"] = base
    for i, key in enumerate(NUMERIC):
        out[key] = terms[:,i]
    offset = len(NUMERIC)
    for key, levels in zip(CATEGORIES,prep.named_transformers_["categories"][-1].categories_):
        out[key] = terms[:,offset:offset+len(levels)].sum(axis=1)
        offset += len(levels)
    np.testing.assert_allclose(expit(base+out[FEATURES].sum(axis=1)),
                               pipe.predict_proba(rows[FEATURES])[:,1],atol=1e-10)
    return out

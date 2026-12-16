"""Point-in-time revenue exposure and discounted margin scenarios."""
import json

import numpy as np
import pandas as pd
from scipy.special import expit

from .ml_features import FEATURES
from .validation import require

SEGMENTS = ["new_customer","loyal","high_value","low_engagement",
            "payment_risk","service_issue","annual_contract"]
CUTOFF = "2025-12-31"


def value(frame, config):
    x = frame.copy()
    p = x.churn_probability
    require(x.customer_id.is_unique and x.customer_id.notna().all(), "Duplicate or absent ID")
    require(pd.api.types.is_numeric_dtype(p) and p.notna().all() and p.between(0,1).all(),
            "Invalid churn probability")
    mrr = x.current_mrr_cents
    require(pd.api.types.is_integer_dtype(mrr) and (mrr>0).all(), "Expected positive MRR cents")
    require(x.cutoff.eq(CUTOFF).all() and x.as_of.eq(CUTOFF).all(), "Cutoff mismatch")
    months, margin = config["months"],config["margin"]
    survival, rate = config["monthly_survival"],config["annual_discount"]
    require(type(months) is int and 1<=months<=120 and 0<=margin<=1 and 0<=survival<=1
            and np.isfinite(rate) and rate>=0, "Invalid value assumptions")
    x["horizon_end"] = (pd.Timestamp(CUTOFF)+pd.Timedelta(days=30)).date().isoformat()
    x["exposure_cents"] = p*mrr
    # Conditional on keeping the customer for the next renewal.
    factor = sum(survival**(t-1)/(1+rate)**(t/12) for t in range(1,months+1))
    x["future_margin_cents"] = mrr*margin*factor
    x["value_band"] = np.select([x.future_margin_cents>=20000,x.future_margin_cents>=10000],
                                ["high","medium"],"low")
    return x


def load_customers(root, config):
    ml, analytics = root/"ml",root/"analytics"
    profiles = pd.read_csv(analytics/"customer_360.csv")
    flags = pd.read_csv(analytics/"customer_segments.csv")
    scores = pd.read_csv(ml/"scores.csv")
    meta = json.loads((ml/"metadata.json").read_text())
    require(meta["model"]=="logistic" and scores.model_version.eq(meta["version"]).all(),
            "Expected the Phase 3 logistic model and matching scores")
    require(profiles.as_of.eq(CUTOFF).all() and flags.as_of.eq(CUTOFF).all(),
            "Use unfiltered year-end analytics")
    active = profiles[profiles.status=="active"]
    require(active.cancelled.isna().all() and active.signup_date.le(CUTOFF).all()
            and active.current_mrr_cents.eq(active.fee_cents).all(), "Invalid active history")
    shap = pd.read_parquet(ml/"linear_shap.parquet")
    require(shap.cutoff.eq(CUTOFF).all(), "Future or stale explanations")
    for source in (active,flags,shap):
        require(set(source.customer_id)==set(scores.customer_id), "Population mismatch")
    keep = ["customer_id","as_of","region","plan","value_cents","avg_monthly_cents",
            "tenure_days","current_mrr_cents"]
    x = active[keep].merge(flags,on=["customer_id","as_of"],validate="1:1")
    x = value(x.merge(scores,on="customer_id",validate="1:1"),config)
    bands = np.select([x.churn_probability>=meta["high"],x.churn_probability>=meta["medium"]],
                      ["high","medium"],"low")
    require((bands==x.risk_category).all(), "Risk bands inconsistent with model metadata")
    shap = shap.set_index("customer_id",verify_integrity=True).loc[x.customer_id]
    contributions = shap[FEATURES].to_numpy()
    np.testing.assert_allclose(expit(shap.base_logit.to_numpy()+contributions.sum(axis=1)),
                               x.churn_probability,atol=1e-9)
    order = np.argsort(-contributions,axis=1,kind="stable")
    for rank in range(3):
        idx = order[:,rank]
        vals = contributions[np.arange(len(x)),idx]
        x[f"factor_{rank+1}"] = np.where(vals>0,np.array(FEATURES)[idx],"")
        x[f"logit_{rank+1}"] = np.maximum(0,vals)
    return x

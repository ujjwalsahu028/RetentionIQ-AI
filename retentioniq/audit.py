"""Full-data reconciliation for the default 24-month portfolio."""
from contextlib import closing
import json

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .dashboard_data import history, read_db, scenario
from .dashboard_store import bundle
from .decisions import exposure
from .generate import digest
from .linear_explanation import linear_shap
from .ml_features import FEATURES, TARGET, features, sample
from .models import load_verified, metrics
from .validation import require
from .value import CUTOFF, load_customers


def compare(left,right,keys):
    pd.testing.assert_frame_equal(left.sort_values(keys).reset_index(drop=True),
        right.sort_values(keys).reset_index(drop=True),check_dtype=False,
        check_like=True,rtol=1e-8,atol=1e-9)


def verify(root,trusted):
    ml=root/"ml"
    quality=json.loads((root/"quality.json").read_text())
    for name,expected in quality["sha256"].items():
        path=(root/name).resolve()
        require(path.is_relative_to(root) and digest(path)==expected,"Phase 1 checksum mismatch")
        require(path.with_suffix(".parquet").is_file(),"Parquet missing")
    profiles,customers,meta,config=bundle(root)
    require(meta["features"]==FEATURES and meta["model"]=="logistic","Unexpected model or inputs")
    model=load_verified(ml,{"pipeline.skops":trusted})
    require(list(model.feature_names_in_)==FEATURES,"Model feature order changed")
    with closing(read_db(root)) as db,threadpool_limits(limits=2):
        require(db.execute("pragma integrity_check").fetchall()==[("ok",)] and
                not db.execute("pragma foreign_key_check").fetchone(),"Integrity failure")
        for name,n in quality["counts"].items():
            require(name.isidentifier() and db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]==n,
                    "Source count mismatch")
        cash=db.execute("SELECT sum(paid_cents) FROM payments").fetchone()[0]
        monthly=pd.read_csv(root/"analytics/monthly_kpis.csv")
        require(len(profiles)==50000 and len(monthly)==24 and
                cash==profiles.value_cents.sum()==monthly.cash_cents.sum(),"Cash or coverage mismatch")
        base=pd.read_sql_query("SELECT * FROM monthly_kpis ORDER BY month",db)
        compare(base,pd.read_parquet(root/"processed/monthly_kpis.parquet"),"month")
        base=base.rename(columns={"arpc_cents":"arpu_cents"})
        common=monthly.columns.intersection(base.columns)
        compare(base[common],monthly[common],"month")
        totals,groups=[pd.read_parquet(root/f"dashboard/{n}.parquet") for n in ("totals","groups")]
        series,breakdowns=history(totals,groups,CUTOFF)
        compare(series,monthly[series.columns],"month")
        report=pd.read_csv(root/"analytics/churn_breakdowns.csv")
        compare(breakdowns,report[breakdowns.columns],["month","dimension","category"])
        saved=pd.read_parquet(ml/"snapshots.parquet")
        require(saved.groupby("customer_id").split.nunique().max()==1,"Split overlap")
        evaluation=json.loads((ml/"test.json").read_text())["selected"]
        validation=json.loads((ml/"validation.json").read_text())
        require(max(validation,key=lambda m:(validation[m]["ap"],-validation[m]["brier"]))==meta["model"],
                "Winner mismatch")
        for split in ["train","validation","test"]:
            frame=sample(db,split)
            compare(frame,saved[saved.split==split],["cutoff","customer_id"])
            if split=="train":
                training=frame
                continue
            scores=model.predict_proba(frame[FEATURES])[:,1]
            reference=evaluation if split=="test" else validation[meta["model"]]
            measured=metrics(frame[TARGET],scores,meta["threshold"])
            for k,v in measured.items():
                if isinstance(v,dict):
                    for field in v:
                        np.testing.assert_allclose(v[field],reference[k][field])
                else:
                    np.testing.assert_allclose(v,reference[k])
        test=pd.read_csv(ml/"test_scores.csv")
        np.testing.assert_array_equal(test.customer_id,frame.customer_id)
        np.testing.assert_array_equal(test.actual,frame[TARGET])
        np.testing.assert_allclose(scores,test.churn_probability)
        current=features(db,CUTOFF)
        pred=model.predict_proba(current[FEATURES])[:,1]
        np.testing.assert_allclose(pred,customers.set_index("customer_id").loc[current.customer_id,"churn_probability"])
        compare(linear_shap(model,training,current),pd.read_parquet(ml/"linear_shap.parquet"),"customer_id")
    checked=load_customers(root,config)
    compare(checked,customers[checked.columns],"customer_id")
    compare(exposure(checked),pd.read_csv(root/"decisions/exposure.csv"),["dimension","category"])
    comparison,picks=scenario(checked,config["campaigns"],config["budget_cents"])
    prior=pd.read_csv(root/"decisions/recommendations.csv")
    compare(picks,prior[picks.columns],"customer_id")
    require(picks.customer_id.is_unique and picks.net_cents.gt(0).all() and
            picks.cost_cents.sum()<=config["budget_cents"],"Invalid allocation")
    return dict(customers=len(profiles),cash_cents=int(cash),active=len(current),
                snapshots=len(saved),test_ap=evaluation["ap"],mrr_cents=int(customers.current_mrr_cents.sum()),
                exposure_cents=float(checked.exposure_cents.sum()),targets=len(picks),
                net_cents=float(picks.net_cents.sum()))

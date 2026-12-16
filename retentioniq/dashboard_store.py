"""Read-only, bounded caches shared across dashboard pages."""
from contextlib import closing
from hashlib import sha256
import json
import os

import numpy as np
import pandas as pd
import streamlit as st

from .dashboard_data import DATA, read_db
from .manifest import FILES, check_manifest
from .ml_features import FEATURES
from .value import CUTOFF, SEGMENTS
from .validation import require

PAGES = ["Executive Overview","Customer 360","Churn Analytics","Customer Segmentation",
         "Machine Learning","Explainable AI","Revenue-at-Risk","Customer Lifetime Value",
         "Retention Optimization","Reports and Data Quality","About the Project"]


def stamp(root=DATA):
    version=[str(root)]
    paths=list(FILES)
    if (root/"manifest.json").exists() or os.environ.get("RETENTIONIQ_MANIFEST_SHA256"):
        paths.append("manifest.json")
    for name in paths:
        stat=(root/name).stat()
        version.append((name,stat.st_mtime_ns,stat.st_size))
    if paths[-1]=="manifest.json":
        verify_release(root,tuple(version),os.environ.get("RETENTIONIQ_MANIFEST_SHA256",""))
    return tuple(version)


@st.cache_data(max_entries=2,show_spinner="Verifying release files...")
def verify_release(root,version,pin):
    check_manifest(root,pin)
    return True


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def bundle(root):
    with closing(read_db(root)) as db:
        db.execute("SELECT customer_id, fee_cents FROM customer_360 LIMIT 1")
        for name in ("billing","usage_events","payments","support_tickets","interruptions"):
            db.execute(f"SELECT customer_id,month FROM {name} LIMIT 1")
    meta = read_json(root/"ml/metadata.json")
    cfg = read_json(root/"decisions/scenario.json")
    require(meta["features"]==FEATURES and meta["model"]=="logistic"
            and cfg["model"]==meta["version"] and cfg["cutoff"]==CUTOFF
            and cfg["horizon_end"]=="2026-01-30" and cfg["synthetic"] is True
            and not any(cfg["filters"].values()),"Incompatible release")
    require(sha256((root/"ml/pipeline.skops").read_bytes()).hexdigest()==meta["hashes"]["pipeline.skops"],
            "Pipeline integrity check failed")
    p = pd.read_csv(root/"analytics/customer_360.csv")
    d = pd.read_csv(root/"decisions/customers.csv",low_memory=False)
    s = pd.read_csv(root/"ml/scores.csv")
    require(p.customer_id.is_unique and p.as_of.eq(CUTOFF).all() and d.cutoff.eq(CUTOFF).all()
            and d.horizon_end.eq("2026-01-30").all() and s.cutoff.eq(CUTOFF).all()
            and s.model_version.eq(meta["version"]).all() and d.model_version.eq(meta["version"]).all(),
            "Cutoff or version mismatch")
    require(s.customer_id.is_unique and d.customer_id.is_unique and
            set(s.customer_id)==set(d.customer_id)==set(p[p.status=="active"].customer_id),
            "Active customer mismatch")
    require(d.churn_probability.between(0,1).all() and d[SEGMENTS].isin([0,1]).all(axis=None),"Invalid scores or flags")
    actual = s.set_index("customer_id").loc[d.customer_id]
    np.testing.assert_allclose(actual.churn_probability,d.churn_probability)
    np.testing.assert_array_equal(actual.risk_category,d.risk_category)
    np.testing.assert_allclose(d.exposure_cents,d.churn_probability*d.current_mrr_cents)
    require(p.current_mrr_cents.sum()==d.current_mrr_cents.sum(),"Inconsistent recurring revenue")
    joined=p.set_index("customer_id").loc[d.customer_id]
    for key in ["plan","region","current_mrr_cents","value_cents","tenure_days"]:
        np.testing.assert_array_equal(joined[key],d[key])
    return p,d,meta,cfg


@st.cache_data(max_entries=1,show_spinner="Replaying the trusted pipeline on December features...")
def replay(version):
    from .models import load_verified
    from .ml_features import features, FEATURES
    # Pin separately from the metadata supplied alongside the model.
    trusted = os.environ.get("RETENTIONIQ_MODEL_SHA256",
        "254d9e31f805805021e2dffa4573369289873a22c1126346e25913d3addd128f")
    pipe = load_verified(DATA/"ml",{"pipeline.skops":trusted})
    with closing(read_db(DATA)) as db:
        current=features(db,CUTOFF)
    saved=pd.read_csv(DATA/"ml/scores.csv").set_index("customer_id")
    scores=pipe.predict_proba(current[FEATURES])[:,1]
    np.testing.assert_allclose(scores,saved.loc[current.customer_id,"churn_probability"],atol=1e-10)
    return len(scores)


@st.cache_data(max_entries=2,show_spinner="Checking model and customer records...")
def portfolio(version):
    return bundle(DATA)


@st.cache_data(max_entries=2,show_spinner=False)
def cubes(version):
    folder = DATA/"dashboard"
    from .dashboard_data import history
    totals,groups=[pd.read_parquet(folder/name) for name in ("totals.parquet","groups.parquet")]
    series,breakdown=history(totals,groups,CUTOFF)
    monthly=pd.read_csv(DATA/"analytics/monthly_kpis.csv")
    pd.testing.assert_frame_equal(series,monthly[series.columns],check_dtype=False)
    require(not breakdown.duplicated(["month","dimension","category"]).any(),"Repeated category")
    return totals,groups


@st.cache_data(max_entries=2,show_spinner="Reading individual contributions...")
def contributions(version):
    frame = pd.read_parquet(DATA/"ml/linear_shap.parquet")
    require(frame.cutoff.eq(CUTOFF).all(),"Explanation cutoff mismatch")
    return frame.set_index("customer_id",verify_integrity=True)


@st.cache_data(max_entries=2,show_spinner="Checking warehouse integrity...")
def quality(version):
    counts = read_json(DATA/"quality.json")["counts"]
    with closing(read_db(DATA)) as db:
        require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)] and
                not db.execute("PRAGMA foreign_key_check").fetchone(),"Integrity check failed")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        require(set(counts)<=tables,"Missing tables")
        actual = {name:db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
                  for name in counts if name.isidentifier()}
    require(actual==counts,"Table counts changed")
    return pd.DataFrame({"Table":list(actual),"Rows":list(actual.values())})

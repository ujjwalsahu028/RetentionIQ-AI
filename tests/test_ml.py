import sqlite3
from contextlib import closing

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from retentioniq.generate import build
from retentioniq.linear_explanation import linear_shap
from retentioniq.ml_features import FEATURES, TARGET, features, sample
from retentioniq.models import candidates, load_verified, metrics, pipeline, save, score, threshold


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ml")
    build(folder, 650)
    return folder/"synthetic.sqlite"


@pytest.fixture(scope="module")
def train(source):
    with closing(sqlite3.connect(source)) as db:
        return sample(db,"train")


def test_cutoff_and_eligibility(source):
    with closing(sqlite3.connect(source)) as db:
        day = "2025-03-31"
        x = features(db,day)
        ids = {r[0] for r in db.execute("SELECT customer_id FROM customer_360 WHERE "
               "signup_date<=? AND (end_date IS NULL OR end_date>?)",(day,day))}
        assert ids==set(x.customer_id) and len(x)==len(ids)
        assert not set(FEATURES)&{"cancelled","status","end_date",TARGET,"customer_id","cutoff"}
        for table in ("cancellations","payments","usage_events","support_tickets","interruptions"):
            db.execute(f"DELETE FROM {table} WHERE month>?",(day,))
        pd.testing.assert_frame_equal(x,features(db,day))
        totals = db.execute("""SELECT sum(active_days) FROM usage_events WHERE
            customer_id=? AND month BETWEEN '2025-01-01' AND '2025-03-01'""",
            (int(x.customer_id.iloc[0]),)).fetchone()[0]
        assert totals==pytest.approx(x.days_3m.iloc[0]*x.months_observed.iloc[0])


def test_split_integrity(source, train):
    with closing(sqlite3.connect(source)) as db:
        valid, test = sample(db,"validation"), sample(db,"test")
    for left,right in [(train,valid),(train,test),(valid,test)]:
        assert not set(left.customer_id)&set(right.customer_id)
        assert pd.Timestamp(left.cutoff.max())+pd.Timedelta(days=30)<pd.Timestamp(right.cutoff.min())
    assert not train.duplicated(["customer_id","cutoff"]).any()


def test_pipeline_and_serialization(train,tmp_path):
    x,y=train[FEATURES],train[TARGET]
    a,b=[pipeline(LogisticRegression(max_iter=500)).fit(x,y) for _ in range(2)]
    np.testing.assert_allclose(a.predict_proba(x),b.predict_proba(x))
    hashes = save(a,tmp_path)
    loaded = load_verified(tmp_path,hashes)
    explanations = linear_shap(loaded,train,train)
    np.testing.assert_allclose(explanations[FEATURES].mean(),0,atol=1e-10)
    unusual = train.head(10).assign(plan="unknown",satisfaction=np.nan)
    result = score(loaded,unusual,"test")
    assert list(result)==["customer_id","cutoff","churn_probability","risk_category","model_version"]
    assert result.churn_probability.between(0,1).all()
    np.testing.assert_allclose(result.churn_probability,a.predict_proba(unusual[FEATURES])[:,1])
    with pytest.raises(ValueError,match="fingerprint"):
        load_verified(tmp_path,{"pipeline.skops":"bad"})


def test_bands(train):
    class Fixed:
        def predict_proba(self,x):
            p = np.array([.01,.025,.05])
            return np.column_stack([1-p,p])
    assert score(Fixed(),train.head(3),"v").risk_category.tolist()==["low","medium","high"]
    with pytest.raises(ValueError):
        score(Fixed(),train.head(3),"v",.5,.1)


def test_baseline_and_ranking(train):
    y = train[TARGET]
    dummy = pipeline(candidates()["dummy"]).fit(train[FEATURES],y)
    p = dummy.predict_proba(train[FEATURES])[:,1]
    report = metrics(y,p,threshold(y,p))
    assert report["ap"]==pytest.approx(y.mean())
    assert report["roc_auc"]==.5
    assert metrics(y,y.to_numpy(),.5)["ap"]>report["ap"]

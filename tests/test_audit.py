"""Release gates, offline integration and targeted dashboard regressions."""
import json
import sqlite3
from contextlib import closing

import numpy as np
import pandas as pd
import pytest

from retentioniq.dashboard_data import DATA, history, select
from retentioniq.manifest import FILES, check_manifest, write_manifest
from retentioniq.ml_features import FEATURES, features
from retentioniq.models import metrics
from retentioniq.retention import allocate, offers

requires_data = pytest.mark.skipif(not (DATA/"dashboard/groups.parquet").exists(),
                                    reason="Run a full release build for the integration suite")


def test_release_tamper(tmp_path):
    for file in FILES:
        path=tmp_path/file
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"data")
    pin=write_manifest(tmp_path)
    check_manifest(tmp_path,pin)
    with pytest.raises(ValueError):
        check_manifest(tmp_path,"")
    (tmp_path/"ml/test.json").write_text("{}")
    with pytest.raises(ValueError):
        check_manifest(tmp_path,pin)
    write_manifest(tmp_path)
    with pytest.raises(ValueError):
        check_manifest(tmp_path,pin)


@requires_data
def test_every_slice():
    totals=pd.read_parquet(DATA/"dashboard/totals.parquet")
    groups=pd.read_parquet(DATA/"dashboard/groups.parquet")
    profiles=pd.read_csv(DATA/"analytics/customer_360.csv")
    revenue=pd.read_csv(DATA/"analytics/revenue.csv")
    for region in ["All",*profiles.region.unique()]:
        for plan in ["All",*profiles.plan.unique()]:
            m,g=history(totals,groups,"2025-12-31",region,plan)
            assert len(m)==24
            sub=select(profiles,region,plan)
            expected=select(revenue,region,plan).groupby("month").cash_cents.sum()
            np.testing.assert_array_equal(m.cash_cents,expected)
            close=pd.to_datetime(sub.cancelled,format="%Y-%m-%d")
            joins=pd.to_datetime(sub.signup_date)
            for r in m.itertuples():
                month=pd.Timestamp(r.month)
                end=month+pd.offsets.MonthEnd()
                active=(joins<=end)&~(close<=end)
                opening=(joins<month)&~(close<month)
                assert r.active==active.sum() and r.opening==opening.sum()
                assert r.lost==(opening&~active).sum()
                assert r.mrr_cents==sub.fee_cents[active].sum()
                assert r.customers==(joins<=end).sum()
            by=g.groupby(["month","dimension"])[["lost","opening"]].sum()
            assert len(by)==230
            np.testing.assert_array_equal(by,m.set_index("month").loc[by.index.get_level_values(0),["lost","opening"]])


@requires_data
def test_holdout_evaluation():
    meta=json.loads((DATA/"ml/metadata.json").read_text())
    assert meta["features"]==FEATURES
    rows=pd.read_csv(DATA/"ml/test_scores.csv",float_precision="round_trip")
    scores=metrics(rows.actual,rows.churn_probability.to_numpy(),meta["threshold"])
    actual=json.loads((DATA/"ml/test.json").read_text())["selected"]
    assert scores==actual
    cal=pd.read_csv(DATA/"ml/calibration.csv")
    assert cal.n.sum()==len(rows)
    assert np.average(cal.observed,weights=cal.n)==pytest.approx(rows.actual.mean())
    assert rows.cutoff.eq("2025-11-30").all()


@requires_data
def test_campaign_comparisons():
    x=pd.read_csv(DATA/"decisions/customers.csv",low_memory=False)
    cfg=json.loads((DATA/"decisions/scenario.json").read_text())
    options=offers(x,cfg["campaigns"])
    baseline=pd.read_csv(DATA/"decisions/comparison.csv").set_index("scenario")
    for name,row in baseline.iterrows():
        subset=options[options.campaign==name] if name not in ("mixed","risk_first") else options
        picks,_=allocate(subset,int(row.budget_cents),risk_only=name=="risk_first")
        assert len(picks)==row.targets and picks.customer_id.is_unique
        assert (picks.net_cents>0).all()
        assert picks.cost_cents.sum()==row.spent_cents<=row.budget_cents
        assert picks.net_cents.sum()==pytest.approx(row.net_cents)
    sensitivity=pd.read_csv(DATA/"decisions/sensitivity.csv")
    assert (sensitivity.spent_cents<=sensitivity.budget_cents).all()
    np.testing.assert_allclose(sensitivity.retained_cents-sensitivity.spent_cents,sensitivity.net_cents)


@requires_data
def test_resolution_after_cutoff():
    with closing(sqlite3.connect((DATA/"synthetic.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("CREATE TEMP TABLE support_tickets AS SELECT * FROM main.support_tickets WHERE month>='2025-07-01'")
        db.execute("CREATE INDEX temp.ticket_idx ON support_tickets(customer_id,month)")
        day="2025-09-30"
        before=features(db,day,6,7)
        db.execute("UPDATE support_tickets SET resolved_date='2025-10-01' WHERE resolved_date IS NULL")
        pd.testing.assert_frame_equal(before,features(db,day,6,7))


def test_missing_release_stops_before_render(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from retentioniq import dashboard_store
    from retentioniq.dashboard_data import ROOT

    def unavailable():
        raise FileNotFoundError("missing")
    monkeypatch.setattr(dashboard_store,"stamp",unavailable)
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=60).run()
    assert app.error and not app.exception and not app.get("plotly_chart")


@requires_data
def test_filters_and_empty_state():
    from streamlit.testing.v1 import AppTest
    from retentioniq.dashboard_data import ROOT
    from retentioniq.dashboard_store import PAGES
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=90).run()
    app.sidebar.selectbox[0].select("East")
    app.sidebar.selectbox[1].select("Pro").run()
    assert not app.error and not app.exception
    app.radio[0].set_value(PAGES[1]).run()
    app.text_input[0].set_value("99999999").run()
    assert app.info and not app.error
    app.radio[0].set_value(PAGES[6]).run()
    app.sidebar.selectbox[2].select("new_customer").run()
    assert app.info and not app.error and not app.exception


@requires_data
def test_independent_value_and_ranking():
    x=pd.read_csv(DATA/"decisions/customers.csv",low_memory=False)
    config=json.loads((DATA/"decisions/scenario.json").read_text())
    survival=config["monthly_survival"]
    discount=(1+config["annual_discount"])**(1/12)
    ratio=survival/discount
    factor=(1-ratio**config["months"])/(1-ratio)/discount
    np.testing.assert_allclose(x.future_margin_cents,x.current_mrr_cents*config["margin"]*factor)
    np.testing.assert_allclose(x.exposure_cents,x.current_mrr_cents*x.churn_probability)
    ranked=x.dropna(subset=["rank"]).sort_values("rank")
    assert ranked.best_net_cents.gt(0).all() and ranked.best_net_cents.is_monotonic_decreasing
    picks=pd.read_csv(DATA/"decisions/recommendations.csv")
    assert picks.net_cents.is_monotonic_decreasing
    assert set(picks.customer_id)==set(x.loc[x.selected,"customer_id"])
    for name,rule in config["campaigns"].items():
        rows=picks[picks.campaign==name]
        if rule["segment"]!="all":
            assert rows[rule["segment"]].eq(1).all()
        np.testing.assert_allclose(rows.net_cents,
            rows.churn_probability*rule["effect"]*rows.future_margin_cents-rule["contact"]-rule["discount"])

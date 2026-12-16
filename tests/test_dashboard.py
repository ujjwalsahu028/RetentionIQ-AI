import io
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from retentioniq.dashboard_data import DATA, ROOT, csv_bytes, history, scenario, select
from retentioniq.dashboard_store import PAGES, bundle


def test_export():
    df=pd.DataFrame({"=header":[" +cmd","=X","@SUM","-X","safe"],"risk":[-1,0,1,2,3]})
    out=pd.read_csv(io.BytesIO(csv_bytes(df)))
    assert out.columns[0]=="'=header"
    assert out.iloc[:,0].tolist()==["' +cmd","'=X","'@SUM","'-X","safe"]
    assert out.risk.iloc[0]==-1


def test_missing(tmp_path):
    with pytest.raises((FileNotFoundError,sqlite3.OperationalError)):
        bundle(tmp_path)
    sqlite3.connect(tmp_path/"synthetic.sqlite").close()
    with pytest.raises(sqlite3.OperationalError):
        bundle(tmp_path)


def test_filter_and_scenario():
    x=pd.DataFrame(dict(region=["East","West"],plan=["Pro","Basic"],customer_id=[1,2],
        future_margin_cents=[10000,5000],churn_probability=[.1,.05],risk_category=["high","low"],
        loyal=[1,0]))
    assert select(x,"East","Pro","loyal","high").customer_id.tolist()==[1]
    assert select(x,region="unknown").empty
    report,selected=scenario(x,dict(offer=dict(segment="all",contact=10,discount=5,effect=.1)),15)
    assert selected.customer_id.tolist()==[1]
    assert report.iloc[-1].net_cents==pytest.approx(85)


def test_startup():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=90).run()
    assert not app.exception and app.title[0].value==PAGES[0]
    if not (DATA/"ml/metadata.json").exists():
        assert app.error


requires_bundle=pytest.mark.skipif(not (DATA/"dashboard/groups.parquet").exists(),
                                    reason="Generate dashboard artifacts for integration checks")


@requires_bundle
def test_dashboard_data():
    profiles,x,meta,cfg=bundle(DATA)
    totals,groups=[pd.read_parquet(DATA/"dashboard"/f"{name}.parquet") for name in ["totals","groups"]]
    m,g=history(totals,groups,"2025-12-31")
    baseline=pd.read_csv(DATA/"analytics/monthly_kpis.csv")
    pd.testing.assert_frame_equal(m,baseline[m.columns],check_dtype=False)
    filtered=select(x,"East","Pro")
    sub,_=history(totals,groups,"2025-12-31","East","Pro")
    assert sub.active.iloc[-1]==len(filtered)
    assert sub.mrr_cents.iloc[-1]==filtered.current_mrr_cents.sum()
    early,_=history(totals,groups,"2024-10-01","East")
    assert len(early)==10
    comparison,chosen=scenario(x,cfg["campaigns"],cfg["budget_cents"])
    prior=pd.read_csv(DATA/"decisions/recommendations.csv")
    assert set(chosen.customer_id)==set(prior.customer_id)
    assert chosen.net_cents.sum()==pytest.approx(prior.net_cents.sum())
    assert x.model_version.eq(meta["version"]).all()
    assert len(profiles)==m.customers.iloc[-1]
    assert x.exposure_cents.sum()==pytest.approx((x.churn_probability*x.current_mrr_cents).sum())


@requires_bundle
def test_all_pages():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=90).run()
    for page in PAGES:
        app.radio[0].set_value(page).run()
        assert not app.exception and not app.error,(page,app.exception,app.error)
        assert app.title[0].value==page
        if page==PAGES[9]:
            assert len(app.get("download_button"))==6
    app.radio[0].set_value(PAGES[8]).run()
    app.number_input[0].set_value(0.)
    app.button[0].click().run()
    assert not app.exception and not app.error and app.info
    app.radio[0].set_value(PAGES[2]).run()
    app.sidebar.selectbox[-1].select("2024-01-01").run()
    assert app.info and not app.exception

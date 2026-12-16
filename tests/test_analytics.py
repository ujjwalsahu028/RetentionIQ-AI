import sqlite3
from contextlib import closing

import pandas as pd
import pytest

from retentioniq.generate import build
from retentioniq.analytics import reports, insights, DIMENSIONS


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    root = tmp_path_factory.mktemp("bi")
    build(root, 420)
    return root/"synthetic.sqlite"


@pytest.fixture(scope="module")
def mart(source):
    return reports(source)


def test_reconcile(source, mart):
    with closing(sqlite3.connect(source)) as db:
        payments = pd.read_sql_query("SELECT * FROM payments", db)
        baseline = pd.read_sql_query("SELECT * FROM monthly_kpis ORDER BY month", db)
        users = pd.read_sql_query("SELECT * FROM customer_360", db)
    monthly = mart["monthly_kpis"]
    for field in set(monthly) & set(baseline):
        pd.testing.assert_series_equal(monthly[field], baseline[field])
    for row in monthly.itertuples():
        opening = (users.signup_date<row.month) & ~(users.end_date.fillna("9999")<row.month)
        assert row.opening==opening.sum()
        assert row.lost==(opening & users.end_date.str.startswith(row.month[:7], na=False)).sum()
    p = mart["customer_360"]
    assert len(p)==p.customer_id.nunique()==420
    assert p.payment_attempts.sum()==len(payments)
    assert p.value_cents.sum()==payments.paid_cents.sum()==mart["revenue"].cash_cents.sum()
    assert p.revenue_share.sum()==pytest.approx(1)
    by_month = mart["revenue"].groupby("month")[["cash_cents","mrr_cents","served"]].sum()
    pd.testing.assert_frame_equal(by_month,monthly.set_index("month")[by_month.columns])
    assert pd.isna(monthly.churn_rate.iloc[0])
    for dimension in DIMENSIONS:
        rows = mart["churn_breakdowns"].query("dimension==@dimension")
        totals = rows.groupby("month")[["opening","lost"]].sum()
        pd.testing.assert_frame_equal(totals,monthly.query("opening>0").set_index("month")[totals.columns])


def test_censoring(source, mart):
    with closing(sqlite3.connect(source)) as db:
        baseline = pd.read_sql_query("SELECT * FROM cohort_retention", db)
    c = mart["cohort_retention"]
    assert c.retention.isna().any()
    for r in c.itertuples():
        if r.target>"2025-12-31":
            assert pd.isna(r.retained) and pd.isna(r.revenue_retention)
        else:
            match = baseline[(baseline.signup_date==r.signup_date)&
                             (baseline.month==r.target[:7]+"-01")].iloc[0]
            assert r.retained==match.retained and r.retention==match.retention
            users = mart["customer_360"]
            group = users[users.signup_date==r.signup_date]
            assert r.revenue_retention==pytest.approx(
                group[group.cancelled.fillna("9999")>r.target].fee_cents.sum()/group.fee_cents.sum())


def test_segments(mart):
    s = mart["customer_segments"].set_index("customer_id")
    p = mart["customer_360"].query("status=='active'").set_index("customer_id")
    assert s.index.equals(p.index)
    assert (s.high_value==p.value_cents.ge(30000)).all()
    assert (s.new_customer==p.tenure_days.le(90)).all()
    assert (s.payment_risk==p.failures.ge(2)).all()
    assert (s.service_issue==((p.complaints>0)|(p.tickets/p.months_served>=.25))).all()
    assert (s.low_engagement==(p.avg_active_days<8)).all()
    assert (s.annual_contract==(p.contract=="annual")).all()
    assert (s.loyal==((p.tenure_days>=365)&(p.engagement!="low")&(p.failures==0))).all()


def test_filters(source):
    f = reports(source, start="2025-01-01", as_of="2025-06-30", region="East", plan="Basic")
    assert len(f["monthly_kpis"])==6
    p = f["customer_360"]
    assert len(p)>0 and (p.region=="East").all() and (p.plan=="Basic").all()
    assert p.signup_date.min()<"2025-01-01"
    assert p.cancelled.dropna().max()<="2025-06-30"
    assert "No served" in insights(reports(source, plan="unknown' OR 1=1"))
    with pytest.raises(ValueError):
        reports(source, as_of="2025-05-15")


def test_no_future(source, tmp_path):
    import shutil
    copy = shutil.copy(source, tmp_path)
    before = reports(copy, as_of="2024-09-30")
    with closing(sqlite3.connect(copy)) as db:
        for table in ["payments","cancellations","support_tickets","usage_events","interruptions"]:
            db.execute(f"DELETE FROM {table} WHERE month>'2024-09-30'")
        db.commit()
    after = reports(copy, as_of="2024-09-30")
    for name in before:
        pd.testing.assert_frame_equal(before[name],after[name])


def test_empty_database(tmp_path):
    path = tmp_path/"empty.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE billing(month TEXT)")
    with pytest.raises(ValueError, match="Empty"):
        reports(path)

def test_extinct_selection(source, tmp_path):
    import shutil
    copy = shutil.copy(source, tmp_path)
    with closing(sqlite3.connect(copy)) as db:
        db.execute("UPDATE customers SET region='single' WHERE customer_id=(SELECT customer_id "
                   "FROM cancellations ORDER BY cancelled LIMIT 1)")
        db.commit()
    frames = reports(copy, start="2025-12-01", region="single")
    last = frames["monthly_kpis"].iloc[-1]
    assert last.customers==last.churned==1
    assert last.served==last.active==last.mrr_cents==0
    assert pd.isna(last.churn_rate)
    assert "0 active" in insights(frames)

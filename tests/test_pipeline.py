import sqlite3

import pandas as pd
import pytest

from retentioniq.generate import build
from retentioniq.features import snapshot


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    root = tmp_path_factory.mktemp("warehouse")
    return root, build(root, size=600)


@pytest.fixture
def db(run):
    conn = sqlite3.connect(run[0] / "synthetic.sqlite")
    yield conn
    conn.close()


def test_keys_and_constraints(db):
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    assert not db.execute("pragma foreign_key_check").fetchall()
    assert db.execute("select count(distinct customer_id) from customers").fetchone()==(600,)
    assert not db.execute("""select 1 from customer_360 where end_date<signup_date
        or (status='active')!=(end_date is null)""").fetchone()
    assert not db.execute("""select 1 from payments join customer_360 using(customer_id)
        where paid_cents<0 or payment_date<signup_date or payment_date>end_date""").fetchone()


def test_future_invariance_and_boundary(db):
    cutoff = pd.Timestamp("2025-10-31")
    before = snapshot(db, cutoff)
    assert set(before.churn_30d)=={0,1}
    assert not {"reason","cancelled","end_date","status"} & set(before)
    db.execute("update payments set paid_cents=0 where payment_date>'2025-10-31'")
    db.execute("delete from support_tickets where created_date>'2025-10-31'")
    db.execute("delete from usage_events where event_date>'2025-10-31'")
    db.execute("delete from interruptions where event_date>'2025-10-31'")
    db.execute("delete from cancellations where cancelled>'2025-10-31'")
    a,b = map(int,before.customer_id.iloc[:2])
    db.executemany("insert into cancellations values (?,?,?,?)",
                   [(a,"2025-11-01","2025-11-30","value"),(b,"2025-12-01","2025-12-01","value")])
    after = snapshot(db, cutoff)
    pd.testing.assert_frame_equal(before.iloc[:,:-1],after.iloc[:,:-1])
    assert after.churn_30d.sum()==1 and after.iloc[0].churn_30d==1


def test_exports_and_kpis(run):
    root, report = run
    assert report["months_checked"]==24 and report["cohort_cells"]>0
    for name, n in report["counts"].items():
        assert len(pd.read_parquet(root / "raw" / f"{name}.parquet"))==n
    x = pd.read_csv(root / "processed/snapshots.csv")
    assert x.plan.nunique()==3 and x.minutes.nunique()>50 and x.cutoff.nunique()==3
    assert x.churn_30d.mean()>0 and x.churn_30d.mean()<.2
    k = pd.read_csv(root / "processed/monthly_kpis.csv")
    assert k.active.iloc[-1]==600-report["counts"]["cancellations"]
    assert k.retention.iloc[-1]==pytest.approx(1-k.lost.iloc[-1]/k.opening.iloc[-1])


def test_reproducible(tmp_path):
    def hashes(seed):
        return build(tmp_path, 25, seed, "2023-08-01", "2024-04-30")["sha256"]
    first = hashes(12)
    assert first==hashes(12)
    assert first!=hashes(13)


def test_single_customer(tmp_path):
    assert build(tmp_path, 1)["counts"]["customers"]==1


def test_invalid_period(tmp_path):
    with pytest.raises(ValueError):
        build(tmp_path, 5, start="2025-12-18")

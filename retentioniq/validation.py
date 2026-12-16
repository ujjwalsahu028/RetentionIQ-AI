"""Check warehouse relationships and independently reconstruct all KPIs."""
import numpy as np
import pandas as pd


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def validate(db, tables, months, snapshots):
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "SQLite integrity")
    require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "foreign keys")
    invalid = db.execute("""
        SELECT b.customer_id FROM billing b JOIN customer_360 c USING(customer_id)
        LEFT JOIN invoices v USING(customer_id,month)
        LEFT JOIN usage_events u USING(customer_id,month)
        LEFT JOIN support_tickets t USING(customer_id,month)
        LEFT JOIN interruptions i USING(customer_id,month)
        LEFT JOIN cancellations x USING(customer_id,month)
        WHERE b.month<signup_date OR u.event_date IS NOT
          coalesce(x.cancelled,date(b.month,'+1 month','-1 day'))
        OR u.event_date<b.month OR u.event_date>=date(b.month,'+1 month')
        OR active_days>cast(strftime('%d',u.event_date) AS INTEGER)
        OR created_date<b.month OR created_date>u.event_date
        OR resolved_date<created_date OR resolved_date>u.event_date
        OR i.event_date<b.month OR i.event_date>u.event_date
        OR attempts IS NULL OR attempts!=1+(failures>0)
        OR cash!=CASE WHEN reason='nonpayment' THEN 0 ELSE fee_cents END
        LIMIT 1""").fetchone()
    require(invalid is None, f"invoice or activity mismatch {invalid}")
    require(not db.execute("""SELECT 1 FROM payments JOIN usage_events USING(customer_id,month)
        WHERE payment_date<month OR payment_date>event_date LIMIT 1""").fetchone(), "payment dates")

    base = tables["customers"].merge(tables["subscriptions"]).merge(tables["plans"])
    base = base.merge(tables["cancellations"][["customer_id", "cancelled"]], how="left")
    require(len(base) == len(tables["customers"]), "subscription coverage")
    joined = pd.to_datetime(base.signup_date)
    ended = pd.to_datetime(base.cancelled)
    require((ended.isna() | (ended >= joined)).all(), "cancellation dates")
    pay = tables["payments"]
    payments = pay.assign(failed=pay.paid_cents.eq(0)).groupby("month").agg(
        attempts=("attempt", "size"), failures=("failed", "sum"), cash=("paid_cents", "sum"))
    tickets = tables["support_tickets"].groupby("month").size()
    monthly = pd.read_sql_query("SELECT * FROM monthly_kpis ORDER BY month", db).set_index("month")
    cohorts = pd.read_sql_query("SELECT * FROM cohort_retention ORDER BY signup_date,month", db)
    checked = 0
    for first in months:
        day = first + pd.offsets.MonthEnd()
        key = first.date().isoformat()
        opening = (joined < first) & ~(ended < first)
        active = (joined <= day) & ~(ended <= day)
        served = (joined <= day) & ~(ended < first)
        if not served.any():
            continue
        p = payments.loc[key]
        lost = (opening & ~active).sum()
        churn = lost / opening.sum() if opening.any() else np.nan
        count = tickets.get(key, 0)
        expected = dict(served=served.sum(), opening=opening.sum(), lost=lost,
                        active=active.sum(), mrr_cents=base.fee_cents[active].sum(),
                        tenure_days=((day-joined[active]).dt.days+1).mean(),
                        cash_cents=p.cash, failures=p.failures, attempts=p.attempts,
                        tickets=count, exits=(served & ~active).sum(), churned=(ended<=day).sum(),
                        customers=(joined<=day).sum(), churn_rate=churn, retention=1-churn,
                        arpc_cents=p.cash/served.sum(), failure_rate=p.failures/p.attempts,
                        ticket_frequency=count/served.sum())
        np.testing.assert_allclose(monthly.loc[key, list(expected)], list(expected.values()),
                                   rtol=1e-10, err_msg=key)
        rates = active[joined<=day].groupby(base.signup_date).mean()
        actual = cohorts[cohorts.month == key].set_index("signup_date").retention
        pd.testing.assert_series_equal(actual, rates, check_names=False, check_dtype=False)
        checked += 1
    require(checked == len(monthly), "month coverage")
    for cutoff, group in snapshots.groupby("cutoff"):
        day = pd.Timestamp(cutoff)
        eligible = (joined<=day) & ~(ended<=day)
        truth = (ended>day) & (ended<=day+pd.Timedelta(days=30))
        labels = dict(zip(base.customer_id[eligible], truth[eligible].astype(int)))
        require(len(group)==len(labels) and dict(zip(group.customer_id, group.churn_30d))==labels,
                "eligibility or label mismatch")
    return monthly.reset_index(), cohorts

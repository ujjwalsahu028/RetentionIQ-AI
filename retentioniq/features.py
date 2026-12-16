import pandas as pd


def snapshot(db, cutoff):
    """Month-close state. Apply the horizon only after building features."""
    if not cutoff.is_month_end:
        raise ValueError("Expected month end")
    day = cutoff.date().isoformat()
    x = pd.read_sql_query("""
        SELECT c.customer_id, region, age_group, channel, contract, auto_renew, method,
               name AS plan, fee_cents, CAST(julianday(:day)-julianday(signup_date)+1 AS INT) tenure_days,
               active_days, logins, minutes, coalesce(outage_minutes,0) outage_minutes,
               t.customer_id IS NOT NULL ticket, satisfaction,
               t.customer_id IS NOT NULL AND (resolved_date IS NULL OR resolved_date>:day) unresolved,
               (SELECT count(*) FROM payments p WHERE p.customer_id=c.customer_id
                 AND p.payment_date<=:day AND paid_cents=0) failed_attempts
        FROM customers c JOIN subscriptions s USING(customer_id) JOIN plans USING(plan_id)
        JOIN usage_events u USING(customer_id)
        LEFT JOIN interruptions i ON i.customer_id=c.customer_id AND i.month=u.month AND i.event_date<=:day
        LEFT JOIN support_tickets t ON t.customer_id=c.customer_id AND t.month=u.month AND t.created_date<=:day
        WHERE signup_date<=:day AND u.month=date(:day,'start of month')
          AND u.event_date<=:day AND NOT EXISTS
          (SELECT 1 FROM cancellations z WHERE z.customer_id=c.customer_id AND cancelled<=:day)
        ORDER BY c.customer_id""", db, params={"day": day})
    x["satisfaction"] = x["satisfaction"].astype("float64")
    x.insert(0, "cutoff", day)
    end = (cutoff + pd.Timedelta(days=30)).date().isoformat()
    future = {row[0] for row in db.execute(
        "SELECT customer_id FROM cancellations WHERE cancelled>? AND cancelled<=?", (day, end))}
    x["churn_30d"] = x.customer_id.isin(future).astype(int)
    return x

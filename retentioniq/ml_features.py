"""Month-end features from immutable profiles and completed service months."""
import pandas as pd

CATEGORIES = ["plan", "contract", "channel", "method", "region"]
NUMERIC = ["tenure_days", "fee_cents", "auto_renew", "months_observed", "days_1m",
           "days_2m", "days_3m", "days_change", "logins_1m", "minutes_1m",
           "failures_1m", "failures_3m", "reliability", "tickets_3m", "complaints_3m",
           "satisfaction", "unresolved_1m", "outage_minutes_3m"]
FEATURES = CATEGORIES + NUMERIC
TARGET = "churn_30d"
SCHEDULE = {
    "train": (["2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30"], 0, 5),
    "validation": (["2025-09-30"], 6, 7),
    "test": (["2025-11-30"], 8, 9),
}


def features(db, cutoff, low=0, high=9):
    day = pd.Timestamp(cutoff)
    if not day.is_month_end:
        raise ValueError("Use a month-end cutoff")
    current = day.replace(day=1)
    params = dict(day=day.date().isoformat(), current=str(current.date()),
                  previous=str((current-pd.DateOffset(months=1)).date()),
                  start=str((current-pd.DateOffset(months=2)).date()), low=low, high=high)
    frame = pd.read_sql_query("""
    WITH invoices AS (
      SELECT customer_id,month,count(*) attempts,sum(paid_cents=0) failures
      FROM payments WHERE month BETWEEN :start AND :current AND payment_date<=:day
      GROUP BY customer_id,month
    )
    SELECT c.customer_id,:day cutoff,name plan,contract,channel,method,region,
      cast(julianday(:day)-julianday(signup_date)+1 AS INT) tenure_days,fee_cents,auto_renew,
      count(*) months_observed,
      max(CASE WHEN b.month=:current THEN active_days END) days_1m,
      avg(CASE WHEN b.month>=:previous THEN active_days END) days_2m,
      avg(active_days) days_3m,
      max(CASE WHEN b.month=:current THEN active_days END)-
      max(CASE WHEN b.month=:previous THEN active_days END) days_change,
      max(CASE WHEN b.month=:current THEN logins END) logins_1m,
      max(CASE WHEN b.month=:current THEN minutes END) minutes_1m,
      sum((b.month=:current)*v.failures) failures_1m,sum(v.failures) failures_3m,
      1.0-1.0*sum(v.failures)/sum(v.attempts) reliability,
      count(t.customer_id) tickets_3m,sum(coalesce(severity=3,0)) complaints_3m,
      avg(satisfaction) satisfaction,
      sum(b.month=:current AND t.customer_id IS NOT NULL AND
          (resolved_date IS NULL OR resolved_date>:day)) unresolved_1m,
      sum(coalesce(outage_minutes,0)) outage_minutes_3m
    FROM billing b JOIN customers c USING(customer_id)
    JOIN subscriptions USING(customer_id) JOIN plans USING(plan_id)
    JOIN usage_events u USING(customer_id,month) JOIN invoices v USING(customer_id,month)
    LEFT JOIN support_tickets t ON t.customer_id=b.customer_id AND t.month=b.month
      AND t.created_date<=:day
    LEFT JOIN interruptions i ON i.customer_id=b.customer_id AND i.month=b.month
      AND i.event_date<=:day
    WHERE b.month BETWEEN :start AND :current AND u.event_date<=:day
      AND signup_date<=:day AND c.customer_id%10 BETWEEN :low AND :high
      AND NOT EXISTS (SELECT 1 FROM cancellations x WHERE x.customer_id=c.customer_id
                      AND cancelled<=:day)
    GROUP BY c.customer_id HAVING max(b.month)=:current ORDER BY c.customer_id
    """, db, params=params)
    return frame


def sample(db, split):
    dates, low, high = SCHEDULE[split]
    last = db.execute("SELECT date(max(month),'+1 month','-1 day') FROM billing").fetchone()[0]
    rows = []
    for cutoff in dates:
        end = (pd.Timestamp(cutoff)+pd.Timedelta(days=30)).date().isoformat()
        if not last or end>last:
            raise ValueError("Incomplete 30-day follow-up")
        frame = features(db, cutoff, low, high)
        events = db.execute("SELECT customer_id FROM cancellations WHERE cancelled>? AND cancelled<=?",
                            (cutoff,end))
        frame[TARGET] = frame.customer_id.isin({r[0] for r in events}).astype(int)
        frame["split"] = split
        rows.append(frame)
    return pd.concat(rows, ignore_index=True)

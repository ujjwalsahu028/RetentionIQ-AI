"""Small reporting cubes and validation at dashboard boundaries."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from .analytics import DIMENSIONS
from .retention import allocate, offers, summary
from .validation import require
from .value import CUTOFF, SEGMENTS

ROOT = Path(__file__).resolve().parents[1]
DATA = (ROOT / os.environ.get("RETENTIONIQ_DATA","data")).resolve()


def read_db(root):
    return sqlite3.connect((root/"synthetic.sqlite").resolve().as_uri()+"?mode=ro",uri=True)


def build_cube(root=DATA):
    sql = Path(__file__).with_name("mart.sql").read_text()
    with closing(read_db(root)) as db:
        db.execute("PRAGMA cache_size=-100000")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("CREATE TEMP TABLE fact AS "+sql,dict(cutoff=CUTOFF,region=None,plan=None))
        totals = pd.read_sql_query("""SELECT month,region,plan,count(*) served,sum(opening) opening,
          sum(exited*opening) lost,sum(1-opening) acquired,sum(exited) exits,
          sum(mrr_cents) mrr_cents,sum(cash_cents) cash_cents
          FROM fact GROUP BY month,region,plan""",db)
        groups = []
        for field in DIMENSIONS:
            groups.append(pd.read_sql_query(f"""SELECT month,region,plan,'{field}' dimension,
                {field} category,count(*) opening,sum(exited) lost FROM fact
                WHERE opening=1 GROUP BY month,region,plan,{field}""",db))
    detail = pd.concat(groups,ignore_index=True)
    monthly,_ = history(totals,detail,CUTOFF)
    baseline = pd.read_csv(root/"analytics/monthly_kpis.csv")
    pd.testing.assert_frame_equal(monthly,baseline[monthly.columns],check_dtype=False)
    folder = root/"dashboard"
    folder.mkdir(exist_ok=True)
    totals.to_parquet(folder/"totals.parquet",index=False)
    detail.to_parquet(folder/"groups.parquet",index=False)
    print("Verified monthly series",len(monthly),len(detail))


def select(x,region="All",plan="All",segment="All",risk="All"):
    for field,label in (("region",region),("plan",plan),("risk_category",risk)):
        if label!="All":
            x = x[x[field]==label]
    if segment!="All":
        require(segment in SEGMENTS,"Unknown segment")
        x = x[x[segment]==1]
    return x


def history(totals,groups,day,region="All",plan="All"):
    selected = select(totals,region,plan)
    m = selected[selected.month<=day].groupby("month",as_index=False).sum(numeric_only=True)
    m["active"] = m.served-m.exits
    m["customers"] = m.acquired.cumsum()
    m["churn_rate"] = m.lost/m.opening.replace(0,np.nan)
    m["retention"] = 1-m.churn_rate
    m["arpu_cents"] = m.cash_cents/m.served
    g = select(groups,region,plan)
    g = g[g.month<=day].groupby(["month","dimension","category"],as_index=False)[["opening","lost"]].sum()
    g["churn_rate"] = g.lost/g.opening
    return m,g


def csv_bytes(frame):
    def protect(v):
        if isinstance(v,str) and (v.startswith(("\t","\r","\n")) or
                                  v.lstrip("\ufeff \t\r\n").startswith(("=","+","-","@"))):
            return "'"+v
        return v
    out = frame.copy()
    out.columns = [protect(c) for c in frame.columns]
    for col in out.select_dtypes(include=["object","string","category"]):
        out[col] = out[col].map(protect)
    return out.to_csv(index=False).encode("utf-8-sig")


def scenario(x, campaigns, budget):
    require(len(x)>0 and bool(campaigns),"Select eligible customers and at least one action")
    options = offers(x,campaigns)
    picked,bound = allocate(options,budget)
    risk,_ = allocate(options,budget,risk_only=True)
    comparison = pd.DataFrame([summary("No action",options.iloc[:0],budget),
        summary("Risk first",risk,budget),summary("Mixed",picked,budget,bound)])
    return comparison,picked.sort_values("net_cents",ascending=False)


def activity(root,customer_id):
    with closing(read_db(root)) as db:
        return pd.read_sql_query("""SELECT b.month,u.active_days,u.logins,u.minutes,
            v.cash/100.0 paid_sgd,v.attempts,v.failures,t.category,t.severity,t.satisfaction,
            t.created_date,t.resolved_date FROM billing b JOIN usage_events u USING(customer_id,month)
            JOIN (SELECT customer_id,month,sum(paid_cents) cash,count(*) attempts,sum(paid_cents=0) failures
            FROM payments WHERE customer_id=? GROUP BY customer_id,month) v USING(customer_id,month)
            LEFT JOIN support_tickets t USING(customer_id,month)
            WHERE b.customer_id=? AND b.month<=? ORDER BY b.month""",
            db,params=(int(customer_id),int(customer_id),CUTOFF))


if __name__=="__main__":
    build_cube()

"""Point-in-time reporting from the read-only Phase 1 warehouse."""
import argparse
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd

from .validation import require

ROOT = Path(__file__).parent
DIMENSIONS = ("plan", "region", "contract", "method", "channel", "tenure",
              "engagement", "support", "payment_history", "service")


def churn_sql():
    groups = " UNION ALL ".join(
        f"""SELECT month,'{field}' dimension,{field} category,count(*) opening,
        sum(exited) lost,avg(exited) churn_rate,avg(ticket) ticket_frequency,
        sum(failures) failures,sum(attempts) attempts
        FROM fact WHERE opening=1 AND month>=:start GROUP BY month,{field}"""
        for field in DIMENSIONS)
    return f"""WITH groups AS ({groups})
        SELECT *, dense_rank() OVER (PARTITION BY month,dimension ORDER BY churn_rate DESC)
        churn_rank FROM groups ORDER BY month,dimension,churn_rank,category"""


def reports(source="data/synthetic.sqlite", *, as_of=None, start=None, region=None, plan=None):
    """Return named DataFrames. Start restricts flows and cohort signup dates only."""
    path = Path(source).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Generate the Phase 1 database first: {path}")
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
        db.create_function("power", 2, pow)
        db.execute("PRAGMA cache_size=-100000")
        db.execute("PRAGMA temp_store=MEMORY")
        try:
            first, last = db.execute("""SELECT min(month),
                date(max(month),'+1 month','-1 day') FROM billing""").fetchone()
        except sqlite3.Error as exc:
            raise ValueError("Expected a Phase 1 database with billing history") from exc
        require(first is not None, "Empty billing history")
        cutoff = date.fromisoformat(as_of or last).isoformat()
        begin = date.fromisoformat(start or first).isoformat()
        require(first<=begin<=cutoff<=last and begin.endswith("-01") and
                pd.Timestamp(cutoff).is_month_end, "Use complete months inside billing history")
        params = dict(cutoff=cutoff, start=begin, region=region, plan=plan)
        db.execute("CREATE TEMP TABLE settings AS SELECT :cutoff cutoff", params)
        db.execute("CREATE TEMP TABLE fact AS "+(ROOT/"mart.sql").read_text(), params)
        db.executescript((ROOT/"analytics.sql").read_text())
        queries = {
            "monthly_kpis": "SELECT * FROM monthly WHERE month>=:start ORDER BY month",
            "customer_360": "SELECT * FROM profiles ORDER BY customer_id",
            "customer_segments": "SELECT * FROM segments ORDER BY customer_id",
            "churn_breakdowns": churn_sql(),
            "cohort_retention": "SELECT * FROM cohorts WHERE signup_date>=:start ORDER BY signup_date,h",
            "revenue": "SELECT * FROM revenue WHERE month>=:start ORDER BY month,plan,region",
            "acquisitions": "SELECT * FROM acquisitions WHERE month>=:start ORDER BY month,channel",
        }
        frames = {name:pd.read_sql_query(sql, db, params=params) for name,sql in queries.items()}
        expected = db.execute("""SELECT count(*) FROM customers
            JOIN subscriptions USING(customer_id) JOIN plans USING(plan_id)
            WHERE signup_date<=:cutoff AND (:region IS NULL OR region=:region)
            AND (:plan IS NULL OR name=:plan)""", params).fetchone()[0]
        require(len(frames["customer_360"])==expected, "Missing customer history")
        for table, value, result in [("billing", "count(*)", "served"),
                                     ("payments", "coalesce(sum(paid_cents),0)", "cash_cents")]:
            total = db.execute(f"""SELECT {value} FROM {table} JOIN customers USING(customer_id)
                JOIN subscriptions USING(customer_id) JOIN plans USING(plan_id)
                WHERE month BETWEEN :start AND :cutoff AND (:region IS NULL OR region=:region)
                AND (:plan IS NULL OR name=:plan)""", params).fetchone()[0]
            require(total==frames["monthly_kpis"][result].sum(), f"{table} reconciliation")
    cohorts = frames["cohort_retention"]
    matrix = cohorts.pivot(index="signup_date", columns="h", values="retention")
    frames["cohort_matrix"] = matrix.reindex(columns=[1,3,6,12]).add_prefix("m").reset_index()
    return frames


def insights(frames):
    m = frames["monthly_kpis"]
    lines = ["# Synthetic subscription analysis", ""]
    if m.empty:
        return "\n".join(lines+["No served customers in this selection."])
    row = m.iloc[-1]
    lines.append(f"Reporting months {m.month.iloc[0][:7]} through {row.month[:7]}. "
                 f"The last month closed with {row.active:,} active customers and "
                 f"SGD {row.mrr_cents/100:,.2f} in MRR.")
    if row.opening:
        lines.append(f"Monthly churn was {row.lost:,}/{row.opening:,} ({row.churn_rate:.2%}).")
    lines.append("")
    revenue = frames["revenue"].groupby("plan").cash_cents.sum().sort_values(ascending=False)
    if not revenue.empty:
        lines.append(f"- {revenue.index[0]} led collections over the period at SGD {revenue.iloc[0]/100:,.2f}.")
    b = frames["churn_breakdowns"]
    b = b[b.month==row.month]
    for dimension in ("engagement", "support", "payment_history", "service", "contract"):
        section = b[b.dimension==dimension]
        if not section.empty:
            rates = [f"{r.category} {r.churn_rate:.2%} ({r.lost}/{r.opening})"
                     for r in section.itertuples()]
            lines.append(f"- Last-month churn by {dimension.replace('_',' ')} from highest to lowest: "
                         + ", ".join(rates)+".")
    plans = b[b.dimension=="plan"]
    if not plans.empty:
        top = plans.sort_values("ticket_frequency").iloc[-1]
        lines.append(f"- {top.category} had the highest last-month ticket frequency among opening "
                     f"customers at {100*top.ticket_frequency:.2f} per 100.")
    c = frames["cohort_retention"]
    mature = c[(c.h==12) & c.retention.notna()].sort_values("retention")
    if len(mature)>1:
        worst, best = mature.iloc[0], mature.iloc[-1]
        lines.append(f"- Month 12 retention ranged from {worst.retention:.2%} "
                     f"({worst.signup_date[:7]}) to {best.retention:.2%} ({best.signup_date[:7]}).")
    lines.extend(["", "Compare the leading groups within tenure and plan before considering outreach. "
                  "These simulated associations do not establish cause or predict individual churn."])
    return "\n".join(lines)+"\n"


def publish(output=Path("data/analytics"), **filters):
    frames = reports(**filters)
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        frame.to_csv(folder / f"{name}.csv", index=False)
    summary = insights(frames)
    (folder/"insights.md").write_text(summary, encoding="utf8")
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="data/synthetic.sqlite")
    parser.add_argument("--output", default="data/analytics")
    for key in ("as-of", "start", "region", "plan"):
        parser.add_argument("--"+key)
    publish(**vars(parser.parse_args()))

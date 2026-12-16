"""RetentionIQ AI local dashboard."""
import sqlite3

import pandas as pd
import streamlit as st
from zipfile import BadZipFile
from retentioniq.runtime import configure

st.set_page_config(page_title="RetentionIQ AI",page_icon=":material/insights:",layout="wide")
try:
    configure()
except (OSError, ValueError, BadZipFile):
    st.error("Unable to verify the packaged portfolio. Restore the matching archive and application release.")
    st.stop()

from retentioniq.dashboard_data import DATA, SEGMENTS, select
from retentioniq.dashboard_store import PAGES, portfolio, quality, stamp, read_json
from retentioniq.dashboard_ui import STYLE, label, table, note, download
from retentioniq.dashboard_pages import trends, profile, segments, learning, explain
from retentioniq.dashboard_decisions import lifetime, optimize, revenue

st.html(STYLE)
st.sidebar.html('<div class="iqbrand">Retention<span>IQ</span> AI</div>')
page=st.sidebar.radio("Workspace",PAGES,label_visibility="collapsed")
index=PAGES.index(page)
st.caption("RETENTIONIQ   /   SYNTHETIC PORTFOLIO   /   SGD")
st.title(page)


def main():
    if index==10:
        st.markdown("### A subscription business in Singapore")
        note("Every subscriber, transaction and cancellation is fictional. No private customer data is used.")
        st.markdown("""The workflow starts with seeded subscription histories and a normalized SQLite warehouse.
SQL views describe churn and retention. A held-out logistic regression ranks 30-day cancellation risk.
Campaign comparisons combine those estimates with assumed intervention costs and effects.

**Reading the numbers**

- Historical churn measures exits among customers active at the start of each month.
- Scores at 31 December 2025 cover the next 30 days. The model has limited discrimination.
- Future contribution and campaign ROI are synthetic scenarios. They cannot establish treatment effects.
- The app reads local outputs. It never retrains models or contacts customers.""")
        return
    version=stamp()
    p,d,meta,cfg=portfolio(version)
    if index==9:
        checks=quality(version)
        st.success("SQLite integrity, foreign keys and source counts passed.")
        table(checks)
        st.subheader("Report library")
        st.caption("Full synthetic portfolio. For filtered downloads use the individual workspace screens.")
        library={"Executive summary":"analytics/monthly_kpis","Churn analysis":"analytics/churn_breakdowns",
                 "Customer segments":"analytics/customer_segments","Revenue exposure":"decisions/exposure",
                 "Default retention comparison":"decisions/comparison"}
        for name,path in library.items():
            download(name,pd.read_csv(DATA/(path+".csv")),path.split("/")[-1])
        results=read_json(DATA/"ml/test.json")
        download("Test evaluation",pd.json_normalize(list(results.values())).assign(
            model=list(results)),"test_results")
        return
    st.sidebar.markdown("**Portfolio filters**")
    region=st.sidebar.selectbox("Region",["All"]+sorted(p.region.unique()))
    plan=st.sidebar.selectbox("Plan",["All"]+sorted(p.plan.unique()))
    if index in (0,2):
        trends(version,select(d,region,plan),region,plan,index==0)
        return
    st.caption("31 December 2025  /  Risk horizon through 30 January 2026")
    if index==1:
        p=select(p,region,plan)
        status=st.sidebar.selectbox("Subscription status",["All","active","cancelled"])
        profile(p if status=="All" else p[p.status==status],d)
        return
    segment=st.sidebar.selectbox("Customer segment",["All"]+SEGMENTS,format_func=label)
    risk=st.sidebar.selectbox("Risk category",["All","low","medium","high"],format_func=label)
    x=select(d,region,plan,segment,risk)
    st.sidebar.caption(f"{len(x):,} active customers")
    if index==4:
        learning(x,meta,version)
    elif x.empty:
        st.info("No eligible customers match these filters. Broaden the selection.")
    elif index==3:
        segments(x)
    elif index==5:
        explain(version,x)
    elif index==6:
        revenue(x)
    elif index==7:
        lifetime(x,cfg)
    elif index==8:
        optimize(x,cfg)


try:
    main()
except (OSError,sqlite3.Error,pd.errors.DatabaseError,ValueError,KeyError,AssertionError,AttributeError,TypeError,IndexError) as exc:
    st.error("This view cannot be verified. Check the configured data directory, release fingerprints and report schemas. See the README for the offline build and verification commands.")
    st.caption(f"Check failed: {type(exc).__name__}. No substitute data is displayed.")

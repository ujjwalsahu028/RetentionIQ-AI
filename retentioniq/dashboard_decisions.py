"""Forward estimates and interactive Phase 4 simulations."""
import pandas as pd
import streamlit as st

from .dashboard_data import DATA, scenario
from .dashboard_ui import cards, chart, download, label, money, note, pct, table
from .decisions import exposure


def revenue(x):
    e=exposure(x)
    high=x[(x.risk_category=="high")&(x.value_band=="high")]
    cards(("Estimated exposure",money(x.exposure_cents.sum())),("Eligible MRR",money(x.current_mrr_cents.sum())),
          ("High risk & value",f"{len(high):,}"),("Their exposure",money(high.exposure_cents.sum())))
    note("Each score through 30 January 2026 is multiplied by one full monthly fee. This scenario does not measure realized losses.")
    for field in ["plan","region","segment","risk_category"]:
        g=e[e.dimension==field]
        chart("Exposure by "+label(field).lower(),g.category.map(label),g.exposure_cents/100,"bar","$")
    st.caption("Segment flags overlap. Forward value is high at S$200 or more in conditional margin.")
    with st.expander("High-risk, high-value accounts"):
        table(high[["customer_id","region","plan","exposure_cents","future_margin_cents"]]
              .sort_values("exposure_cents",ascending=False),height=260)
    download("Revenue exposure",e,"exposure")


def lifetime(x,cfg):
    cards(("Cash collected",money(x.value_cents.sum())),("Avg. historical cash",money(x.value_cents.mean())),
          ("Avg. future margin",money(x.future_margin_cents.mean())))
    note(f"Conditional on the next renewal. The {cfg['months']}-month scenario assumes "
         f"{pct(cfg['margin'])} margin, {pct(cfg['monthly_survival'])} monthly continuation "
         f"and {pct(cfg['annual_discount'])} annual discount. This estimate has no predictive CLV validation.")
    band=x.value_band.value_counts().reindex(["low","medium","high"],fill_value=0)
    chart("Customers by forward value",band.index,band,"bar")
    st.caption("Low under SGD 100, medium from SGD 100 to under 200, high from SGD 200. With default assumptions the bands follow plan tiers.")
    bins=pd.cut(x.value_cents/100,bins=[-1,100,200,300,400,600,float("inf")],
                labels=["0-100",">100-200",">200-300",">300-400",">400-600",">600"])
    count=bins.value_counts(sort=False)
    chart("Historical cash per customer (SGD)",count.index.astype(str),count,"bar")
    for dim in ["plan","region"]:
        st.markdown("**Average per customer by "+dim+"**")
        table(x.groupby(dim,as_index=False)[["value_cents","avg_monthly_cents","future_margin_cents"]].mean().round(0))


def optimize(x,cfg):
    note(f"Effects are hypothetical relative reductions in 30-day risk. Retained value uses {cfg['months']} months of discounted margin. Costs apply to every selected account. No interventions are sent.")
    with st.form("strategy"):
        a,b,c=st.columns(3)
        budget=a.number_input("Budget (SGD)",0.,1000000.,cfg["budget_cents"]/100,step=50.)
        risk=b.number_input("Minimum risk (%)",0.,100.,0.,step=.5)
        value=c.number_input("Minimum margin (SGD)",0.,100000.,0.,step=25.)
        campaigns={}
        st.markdown("**Eligible campaigns**")
        for name,rule in cfg["campaigns"].items():
            enabled=st.checkbox(f"{label(name)} / {label(rule['segment'])}",True,key="enable_"+name)
            a,b,c=st.columns(3)
            contact=a.number_input("Contact cost (SGD)",0.,1000.,rule["contact"]/100,step=.05,key="contact_"+name)
            discount=b.number_input("Discount or reward (SGD)",0.,1000.,rule["discount"]/100,step=.25,key="discount_"+name)
            effect=c.number_input("Assumed effect (%)",0.,100.,100.*rule["effect"],step=1.,key="effect_"+name)
            if enabled:
                campaigns[name]=dict(segment=rule["segment"],contact=round(contact*100),
                                     discount=round(discount*100),effect=effect/100)
        st.form_submit_button("Evaluate allocation",type="primary")
    eligible=x[(x.churn_probability>=risk/100)&(x.future_margin_cents>=100*value)]
    if eligible.empty or not campaigns or any(v["contact"]+v["discount"]==0 for v in campaigns.values()):
        st.warning("Select an eligible audience and at least one campaign. Each enabled campaign needs a positive total cost.")
        return
    with st.spinner("Comparing budget allocations..."):
        report,picked=scenario(eligible,campaigns,round(budget*100))
    row=report.iloc[-1]
    st.subheader("Mixed campaign")
    st.caption(f"{len(eligible):,} meet audience thresholds / {len(picked):,} selected / {money(row.budget_cents)} budget")
    cards(("Spend",money(row.spent_cents)),("Utilization",pct(row.spent_cents/row.budget_cents) if budget else "N/A"),
          ("Prevented exits",f"{row.prevented:.2f}"))
    cards(("Retained contribution",money(row.retained_cents)),("Net benefit",money(row.net_cents)),("ROI",pct(row.roi)))
    chart("Hypothetical net benefit",report.scenario,report.net_cents/100,"bar","$")
    table(report[["scenario","targets","spent_cents","net_cents","prevented"]].round(2))
    st.caption("Mixed targeting allows one positive-benefit offer per person. Large allocations are approximate. Risk first picks the cheapest eligible positive offer in score order.")
    download("Scenario report",report,"retention_scenario")
    if picked.empty:
        st.info("No eligible offer has positive benefit within budget.")
        return
    picks=picked.merge(eligible[["customer_id","plan","region","factor_1","factor_2"]],validate="1:1")
    st.subheader("Recommended priorities")
    table(picks[["customer_id","campaign","net_cents","cost_cents","plan","region","factor_1"]].head(100),height=300)
    download("All recommendations",picks,"recommendations")

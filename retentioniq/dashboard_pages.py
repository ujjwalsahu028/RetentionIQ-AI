"""Customer, trend and prediction screens."""
import numpy as np
import pandas as pd
import streamlit as st
from scipy.special import expit

from .dashboard_data import DATA, ROOT, activity, history, select
from .value import CUTOFF
from .dashboard_store import contributions, cubes, read_json, replay
from .dashboard_ui import NAVY, cards, chart, download, label, money, note, pct, picker, table
from .ml_features import FEATURES
from .validation import require


def trends(version, x, region, plan, overview):
    totals, groups = cubes(version)
    month = st.sidebar.selectbox("Reporting month",sorted(totals.month.unique(),reverse=True),
                                 format_func=lambda d:pd.Timestamp(d).strftime("%B %Y"))
    m,g = history(totals,groups,month,region,plan)
    if m.empty or m.month.iloc[-1]!=month:
        st.info("No customers served in this month. Choose a later month or another market.")
        return
    last = m.iloc[-1]
    current = g[g.month==month]
    st.caption(f"Month ending {(pd.Timestamp(month)+pd.offsets.MonthEnd()):%d %B %Y}  /  SGD  /  Historical results")
    cards(("Total customers",f"{last.customers:,}"),("Active at close",f"{last.active:,}"),
          ("Monthly churn",pct(last.churn_rate)),("Retention",pct(last.retention)))
    if overview:
        metrics = [("Recurring revenue",money(last.mrr_cents)),("Monthly ARPU",money(last.arpu_cents))]
        if month==CUTOFF[:7]+"-01":
            require(last.active==len(x) and last.mrr_cents==x.current_mrr_cents.sum(),"Forecast population")
            metrics.extend([("Est. exposure / 30 days",money(x.exposure_cents.sum())),
                            ("High risk / 30 days",f"{x.risk_category.eq('high').sum():,}")])
        cards(*metrics)
        if len(metrics)==2:
            st.caption("Risk estimates are available only at December 2025 close.")
        else:
            st.caption("Exposure and high risk use uncalibrated scores through 30 January 2026.")
            m=m.copy()
            m.loc[m.month==month,"exposure_cents"]=x.exposure_cents.sum()
            m.loc[m.month==month,"high_risk"]=x.risk_category.eq("high").sum()
    if last.opening:
        note(f"{last.lost:,} of {last.opening:,} opening customers left. "
             f"{last.acquired:,} signed up. The active base changed by {last.active-last.opening:+,} customers.")
    else:
        note("The opening population was zero, so churn and retention are undefined.")
    left,right=st.columns(2)
    with left:
        chart("Monthly churn",m.month,m.churn_rate,unit="%")
    with right:
        if overview:
            chart("Monthly recurring revenue",m.month,m.mrr_cents/100,unit="$",color=NAVY)
        else:
            chart("Customers lost from opening base",m.month,m.lost,"bar",color=NAVY)
    if overview:
        a,b=st.columns(2)
        with a:
            chart("New customers",m.month,m.acquired,"bar",color=NAVY)
        with b:
            geo = select(totals[totals.month==month],region,plan).groupby("region").mrr_cents.sum()
            chart("MRR by region",geo.index,geo/100,"bar","$")
        plans=current[current.dimension=="plan"]
        chart("Churn by plan",plans.category,plans.churn_rate,"bar","%")
        download("Executive summary",m,"executive_summary")
        return
    st.caption("Rates use the opening base. Engagement, payment declines and outages use the previous month. Support counts cover up to three preceding months.")
    if current.empty:
        st.info("Choose a month with opening customers to compare churn.")
        return
    dims = {"contract":"Contract","plan":"Subscription plan","region":"Region","tenure":"Tenure",
            "engagement":"Engagement","payment_history":"Previous payment decline",
            "support":"Support contacts","service":"Service interruption","method":"Payment method","channel":"Channel"}
    choice=st.selectbox("Compare churn by",list(dims),format_func=dims.get)
    rows=current[current.dimension==choice].sort_values("churn_rate",ascending=False)
    chart(dims[choice],rows.category,rows.churn_rate,"bar","%")
    if len(rows)>1:
        top=rows.iloc[0]
        note(f"{top.category} had the highest observed rate at {pct(top.churn_rate)} "
             f"({top.lost:,} of {top.opening:,}). Group sizes vary. This comparison cannot establish cause.")
    table(rows[["category","opening","lost"]].assign(rate=rows.churn_rate.map(pct)))
    download("Churn analysis",g,"churn_analysis")


def profile(p,x):
    cid=picker(p)
    row=p[p.customer_id==cid].iloc[0]
    st.subheader(f"Customer {cid}")
    st.caption(f"{row.region} / {row.plan} / {row.contract} / {row.channel} / {row.status} since {row.cancelled if row.status=='cancelled' else row.signup_date}")
    cards(("Tenure",f"{row.tenure_days} days"),("Historical cash",money(row.value_cents)),
          ("Avg. days active",f"{row.avg_active_days:.1f}"),("Engagement",row.engagement.title()))
    cards(("Payment attempts",row.payment_attempts),("Failed attempts",row.failures),
          ("Support tickets",row.tickets),("Mean rating",f"{row.satisfaction:.1f} / 5" if pd.notna(row.satisfaction) else "Unrated"))
    if row.status=="active":
        d=x[x.customer_id==cid].iloc[0]
        note(f"Estimated 30-day risk {pct(d.churn_probability)} ({d.risk_category}). "
             f"Conditional 12-month margin {money(d.future_margin_cents)}.")
    else:
        st.caption("Former subscribers are excluded from year-end forecasts.")
    events=activity(DATA,cid)
    chart("Monthly activity in minutes",events.month,events.minutes)
    table(events,height=300)


def segments(x):
    from .decisions import exposure
    e=exposure(x)
    s=e[e.dimension=="segment"].copy()
    s["share"]=s.customers/len(x)
    chart("Active customers by overlapping flag",s.category.map(label),s.customers,"bar")
    table(s[["category","customers","mrr_cents","exposure_cents"]].assign(category=s.category.map(label),share=s.share.map(pct)))
    st.caption("Customers may have multiple flags. Counts and revenue across these rows cannot be added.")
    with st.expander("How the flags are assigned"):
        st.markdown((ROOT/"docs/customer_segmentation.md").read_text(encoding="utf8"))
    download("Segment comparison",s,"segments")


def learning(x,meta,version):
    ml=DATA/"ml"
    validation=read_json(ml/"validation.json")
    result=read_json(ml/"test.json")
    test=result["selected"]
    st.subheader("Logistic regression")
    st.caption("Fixed November 2025 test cohort. Portfolio filters apply only to the current risk distribution.")
    cards(("Average precision",f"{test['ap']:.4f}"),("ROC AUC",f"{test['roc_auc']:.4f}"),
          ("Brier score",f"{test['brier']:.5f}"),("Decision threshold",pct(meta["threshold"])))
    cards(*[(label(k),pct(test[k])) for k in ("precision","recall","f1")],
          ("Top 5% lift",f"{test['top_5']['lift']:.2f}x"))
    note(f"Average precision (PR summary) for the prior baseline was {result['prior']['ap']:.4f}. "
         "Discrimination is weak. Scores have no separate calibration fit.")
    st.subheader("Validation comparison")
    rows=pd.DataFrame(validation).T[["ap","roc_auc","precision","recall","f1","brier","threshold"]].astype(float)
    rows.index=rows.index.map(dict(dummy="Training prior",logistic="Logistic regression",forest="Random forest",
                                    hist="Histogram boosting",xgb="XGBoost"))
    report=rows.rename_axis("model").reset_index()
    table(report.round(5))
    st.subheader("Test confusion matrix")
    table(pd.DataFrame(test["confusion"],columns=["predicted_stay","predicted_churn"]).assign(
        actual=["Stayed","Churned"])[["actual","predicted_stay","predicted_churn"]])
    cal=pd.read_csv(ml/"calibration.csv")
    st.caption("Calibration by score decile, lowest first")
    table(cal[["n","predicted","observed"]].round(5))
    if len(x):
        chart("December scores by risk band",["Low","Medium","High"],
              x.risk_category.value_counts().reindex(["low","medium","high"],fill_value=0),"bar")
    else:
        st.info("No current scores match these filters.")
    report["split"]="validation"
    for name,t in result.items():
        report.loc[len(report)]=dict(model=name,split="test",**{k:t[k] for k in rows.columns})
    download("Model evaluation",report,"model_evaluation")
    st.caption("Model version "+meta["version"])
    if st.button("Verify December scores with the trained pipeline"):
        try:
            count=replay(version)
            st.success(f"All {count:,} predictions matched the saved scores.")
        except (AssertionError,ValueError,OSError):
            st.error("Replay failed. Verify the model fingerprint and source history before using these predictions.")


def explain(version,x):
    imp=pd.read_csv(DATA/"ml/importance.csv")
    st.caption("Global validation importance measures the decrease in average precision (AP) over five shuffles.")
    chart("Largest mean AP decreases",imp.feature.head(7).map(label),imp.ap_drop.head(7),"bar","score")
    st.caption("Small differences are noisy. Correlated features can mask each other.")
    cid=picker(x)
    row=contributions(version).loc[cid]
    values=row[FEATURES].astype(float)
    p=x.loc[x.customer_id==cid,"churn_probability"].iloc[0]
    require(np.isclose(expit(row.base_logit+values.sum()),p),"Score does not match explanation")
    cards(("Reference score",pct(expit(row.base_logit))),("Customer score",pct(p)))
    top=values.loc[values.abs().nlargest(7).index]
    chart("Largest individual SHAP contributions",top.index.map(label),top,"bar","score",
          [NAVY if n<0 else "#AA4A36" for n in top])
    note("Positive contributions raise fitted log-odds relative to training history. Negative contributions reduce them. These associations cannot establish why someone would leave.")
    with st.expander("All contributions"):
        table(values.rename_axis("feature").reset_index(name="log_odds"))

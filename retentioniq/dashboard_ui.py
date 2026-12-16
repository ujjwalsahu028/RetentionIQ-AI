from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .dashboard_data import csv_bytes

TEAL = "#00796F"
NAVY = "#244F79"
STYLE = """<style>
[data-testid="stMainBlockContainer"]{padding-top:3.5rem;max-width:1580px}
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]{background:white}
.iqrow{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,175px),1fr));gap:12px}
.iqcell{padding:15px 17px;background:white;border:1px solid #dae5ed;border-radius:14px;
box-shadow:0 3px 8px #173c6005;min-width:0}
.iqcell small{font-size:13px;color:#475e73;font-weight:550}
.iqcell strong{color:#112e48;font-size:clamp(19px,1.6vw,27px);font-weight:680;
letter-spacing:-.035em;display:block;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
.iqbrand{font-size:23px;color:white;font-weight:750;letter-spacing:-.7px;margin-bottom:14px}
.iqbrand span{color:#68ddc8}
.iqnote{background:#e1f5f0;color:#13554f;padding:14px 18px;border-radius:10px;
border-left:4px solid #00796F;font-size:15px;line-height:1.55}
[data-testid="stSidebar"] label[data-baseweb="radio"]{padding:4px 0}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:2.6rem}
@media(max-width:600px){.iqrow{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.iqcell{padding:12px 9px}.iqcell strong{font-size:17px}.iqcell small{font-size:12px}}
</style>"""


def money(cents):
    return f"S${cents/100:,.2f}"


def pct(rate):
    return "N/A" if pd.isna(rate) else f"{rate:.2%}"


def label(name):
    words = name.replace("_"," ").split()
    acronyms = {"id","sgd","arpu","mrr","roc","auc","ap","roi","shap","f1"}
    return " ".join(w.upper() if w.lower() in acronyms else
                    w.capitalize() if i==0 else w for i,w in enumerate(words))


def cards(*pairs):
    cells = "".join(f"<div class='iqcell'><small>{escape(k)}</small><strong>{escape(str(v))}</strong></div>"
                    for k,v in pairs)
    st.html("<div class='iqrow'>"+cells+"</div>")


def note(message):
    st.html(f"<div class='iqnote'>{escape(message)}</div>")


def table(df,height="auto"):
    data = df.copy()
    formats = {}
    for col in df:
        if col.endswith("_cents") or col.endswith("_sgd"):
            formats[label(col.replace("_cents"," (SGD)").replace("_sgd"," (SGD)"))] = st.column_config.NumberColumn(format="%.2f")
        if col.endswith("_cents"):
            data[col] = data[col]/100
    data.columns = [label(str(c).replace("_cents"," (SGD)").replace("_sgd"," (SGD)")) for c in data]
    st.dataframe(data,hide_index=True,width="stretch",height=height,column_config=formats)


def download(title,df,name):
    st.download_button(title,csv_bytes(df),name+".csv","text/csv",on_click="ignore",
                       icon=":material/download:",key="export_"+name)


def chart(title,x,y,kind="line",unit="",color=TEAL,key=None):
    with st.container(border=True):
        st.markdown("**"+title+"**")
        if not len(x) or pd.Series(y).isna().all():
            st.caption("No observations for this period and selection.")
            return
        fmt = {"%":".2%","$":",.2f","":",.0f","score":".4f"}[unit]
        prefix = "S$" if unit=="$" else ""
        hover = "%{x}<br>"+prefix+"%{y:"+fmt+"}<extra></extra>"
        horizontal = kind=="bar" and len(x)<=10 and any(len(str(c))>9 for c in x)
        if horizontal:
            trace=go.Bar(y=x,x=y,orientation="h",marker=dict(color=color,cornerradius=4),
                         hovertemplate="%{y}<br>"+prefix+"%{x:"+fmt+"}<extra></extra>")
        elif kind=="line":
            trace = go.Scatter(x=x,y=y,mode="lines+markers",line=dict(color=color,width=3),
                               marker=dict(size=5),fill="tozeroy",fillcolor="rgba(12,145,139,0.06)",
                               hovertemplate=hover)
        else:
            trace = go.Bar(x=x,y=y,marker=dict(color=color,cornerradius=5),hovertemplate=hover)
        fig = go.Figure(trace)
        fig.update_layout(height=255,margin=dict(l=4,r=10,t=12,b=4),bargap=.34,
            plot_bgcolor="white",paper_bgcolor="rgba(0,0,0,0)",font=dict(color="#36556E",size=12),
            xaxis=dict(automargin=True,showgrid=False,nticks=5 if kind=="line" else None),
            yaxis=dict(tickprefix=prefix,tickformat=fmt if unit!="$" else ",.0f",
                       gridcolor="#E5EDF3",automargin=True,rangemode="tozero"))
        if horizontal:
            fig.update_layout(height=max(245,len(x)*37+40),
                yaxis=dict(type="category",autorange="reversed",tickprefix="",tickformat="",showgrid=False),
                xaxis=dict(tickprefix=prefix,tickformat=fmt if unit!="$" else ",.0f",
                           showgrid=True,gridcolor="#E5EDF3",nticks=4))
        st.plotly_chart(fig,theme=None,width="stretch",config={"displayModeBar":False},
                        key=key or title)


def picker(df):
    query = st.text_input("Search fictional customer ID",placeholder="Enter an ID or its first digits")
    ids = df.customer_id.astype(str)
    matches = ids[ids.str.startswith(query.strip())]
    if matches.empty:
        st.info("No matching customer. Check the ID or broaden your filters.")
        st.stop()
    return int(st.selectbox("Customer ID",matches.head(100),help="First 100 matches. Type more digits to narrow the list."))

"""Run the synthetic retention decision scenarios."""
import argparse
import json
from pathlib import Path

import pandas as pd

from .retention import allocate, offers, summary
from .value import SEGMENTS, load_customers

CONFIG = Path(__file__).with_name("decision.json")


def exposure(x):
    rows = []

    def add(dimension, label, group):
        rows.append(dict(dimension=dimension,category=label,customers=len(group),
                         mrr_cents=group.current_mrr_cents.sum(),
                         exposure_cents=group.exposure_cents.sum(),
                         historical_cash_cents=group.value_cents.sum(),
                         future_margin_cents=group.future_margin_cents.sum(),
                         expected_exits=group.churn_probability.sum()))

    add("population","all",x)
    for field in ("plan","region","risk_category","value_band"):
        for label,group in x.groupby(field):
            add(field,label,group)
    for flag in SEGMENTS:
        add("segment",flag,x[x[flag]==1])
    add("intersection","high_risk_high_value",x[(x.value_band=="high")&(x.risk_category=="high")])
    return pd.DataFrame(rows)


def run(root=Path("data"), output=Path("data/decisions"), config=CONFIG,
        budget_cents=None, region=None, plan=None, segment=None, risk=None):
    settings = json.loads(config.read_text())
    if budget_cents is not None:
        settings["budget_cents"] = budget_cents
    budget = settings["budget_cents"]
    x = load_customers(root,settings)
    for field, label in [("region",region),("plan",plan),("risk_category",risk)]:
        if label is not None:
            x = x[x[field]==label]
    if segment:
        x = x[x[segment]==1]
    if x.empty:
        raise ValueError("No eligible customers match these filters")
    options = offers(x,settings["campaigns"])
    best = options[options.net_cents>0].sort_values("net_cents",ascending=False,kind="stable")
    best = best.drop_duplicates("customer_id")
    ranked = best[["customer_id","campaign","net_cents"]].assign(rank=range(1,len(best)+1))
    customer = x.merge(ranked,on="customer_id",how="left",validate="1:1").sort_values("rank")
    customer = customer.rename(columns={"campaign":"best_offer","net_cents":"best_net_cents"})
    customer["best_offer"] = customer.best_offer.fillna("no_action")
    comparisons = [summary("no_action",options.iloc[:0],budget)]
    for name in settings["campaigns"]:
        comparisons.append(summary(name,*pack(options[options.campaign==name],budget)))
    risk_pick,_ = allocate(options,budget,risk_only=True)
    comparisons.append(summary("risk_first",risk_pick,budget))
    chosen,bound = allocate(options,budget)
    comparisons.append(summary("mixed",chosen,budget,bound))
    recommendations = chosen.merge(customer,validate="1:1",
        on=["customer_id","churn_probability","future_margin_cents"]).sort_values("net_cents",ascending=False)
    customer["selected"] = customer.customer_id.isin(chosen.customer_id)
    allocations = [summary(name,chosen[chosen.campaign==name],budget)
                   for name in settings["campaigns"]]
    sensitivity = []
    for multiplier in (0.,.5,1.,1.5):
        changed = offers(x,settings["campaigns"],multiplier)
        for scale in (.5,1.,2.):
            row = summary("mixed",*pack(changed,int(budget*scale)))
            row.update(effect_multiplier=multiplier,budget_multiplier=scale)
            sensitivity.append(row)
        fixed = chosen.copy()
        fixed["prevented"] = fixed.churn_probability*(fixed.effect*multiplier).clip(upper=1.)
        fixed["retained_cents"] = fixed.prevented*fixed.future_margin_cents
        fixed["net_cents"] = fixed.retained_cents-fixed.cost_cents
        spend = fixed.cost_cents.sum()
        net = fixed.net_cents.sum()
        sensitivity.append(dict(scenario="fixed_portfolio",targets=len(fixed),
            budget_cents=budget,spent_cents=spend,unused_cents=budget-spend,
            prevented=fixed.prevented.sum(),retained_cents=fixed.retained_cents.sum(),
            net_cents=net,roi=net/spend if spend else None,
            effect_multiplier=multiplier,budget_multiplier=1.))
    reports = dict(customers=customer,exposure=exposure(x),
        high_risk_high_value=customer[(customer.risk_category=="high")&(customer.value_band=="high")],
        comparison=pd.DataFrame(comparisons),recommendations=recommendations,
        allocation=pd.DataFrame(allocations).drop(columns=["budget_cents","unused_cents","gap_bound_cents"]),
        sensitivity=pd.DataFrame(sensitivity))
    output.mkdir(parents=True,exist_ok=True)
    for name,frame in reports.items():
        frame.to_csv(output/f"{name}.csv",index=False)
    settings.update(filters=dict(region=region,plan=plan,segment=segment,risk=risk),
                    cutoff=x.cutoff.iloc[0],horizon_end=x.horizon_end.iloc[0],
                    model=x.model_version.iloc[0],synthetic=True)
    (output/"scenario.json").write_text(json.dumps(settings,indent=2))
    print(reports["exposure"].iloc[0].to_dict())
    print(reports["comparison"].to_string(index=False))
    return reports


def pack(options,budget):
    selected, bound = allocate(options,budget)
    return selected,budget,bound


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("data/decisions"))
    parser.add_argument("--config",type=Path,default=CONFIG)
    parser.add_argument("--budget-cents",type=int)
    parser.add_argument("--region")
    parser.add_argument("--plan")
    parser.add_argument("--risk",choices=["low","medium","high"])
    parser.add_argument("--segment",choices=SEGMENTS)
    run(**vars(parser.parse_args()))

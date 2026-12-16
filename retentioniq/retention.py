"""Multiple-choice campaign selection. Costs and benefits use SGD cents."""
import numpy as np
import pandas as pd

from .validation import require


def offers(customers, campaigns, multiplier=1.0):
    rows = []
    require(bool(campaigns) and customers.customer_id.is_unique, "Invalid population or campaigns")
    for name, rule in campaigns.items():
        contact, discount = rule["contact"], rule["discount"]
        require(0<=rule["effect"]<=1 and multiplier>=0, "Invalid retention effectiveness")
        effect = min(1.,rule["effect"] * multiplier)
        require(all(type(n) is int and n>=0 for n in (contact, discount))
                and contact+discount>0 and 0<=effect<=1, "Invalid intervention parameters")
        eligible = rule["segment"]
        group = customers if eligible=="all" else customers[customers[eligible]==1]
        x = group[["customer_id","churn_probability","future_margin_cents"]].copy()
        x["campaign"] = name
        x["contact_cents"], x["discount_cents"] = contact, discount
        x["cost_cents"] = contact+discount
        x["effect"] = effect
        x["prevented"] = x.churn_probability * effect
        x["retained_cents"] = x.prevented * x.future_margin_cents
        x["net_cents"] = x.retained_cents-x.cost_cents
        rows.append(x)
    return pd.concat(rows,ignore_index=True)


def exact(options, budget):
    # For each spend keep the best feasible choices from processed customers.
    states = {0:(0.,())}
    for _,group in options.groupby("customer_id"):
        updated = states.copy()
        for item in group.itertuples():
            for spent,(net,chosen) in states.items():
                cost = spent+item.cost_cents
                gain = net+item.net_cents
                if cost<=budget and gain>updated.get(cost,(-1,()))[0]:
                    updated[cost] = gain,chosen+(item.Index,)
        states = updated
    gain, ids = max(states.values(),key=lambda v:v[0])
    return options.loc[list(ids)],gain


def allocate(options, budget, risk_only=False):
    require(type(budget) is int and budget>=0, "Budget must be nonnegative integer cents")
    require((options.cost_cents>0).all() and pd.api.types.is_integer_dtype(options.cost_cents)
            and np.isfinite(options.net_cents).all(), "Invalid costs or benefits")
    x = options[(options.net_cents>0)&(options.cost_cents<=budget)].reset_index(drop=True)
    if x.empty:
        return x,0.
    if risk_only:
        ordered = x.sort_values(["churn_probability","cost_cents","customer_id"],
                                ascending=[False,True,True],kind="stable")
        chosen = []
        left = budget
        for item in ordered.drop_duplicates("customer_id").itertuples():
            if item.cost_cents<=left:
                chosen.append(item.Index)
                left -= item.cost_cents
        return x.loc[chosen],None
    if x.cost_cents.nunique()==1:
        ranked = x.sort_values("net_cents",ascending=False,kind="stable").drop_duplicates("customer_id")
        picked = ranked.head(budget//int(x.cost_cents.iloc[0]))
        return picked,float(picked.net_cents.sum())
    if len(x)<=25:
        return exact(x,budget)

    # A nonnegative budget price gives an upper bound on any feasible net gain.
    group = pd.factorize(x.customer_id)[0]
    costs, gains = x.cost_cents.to_numpy(), x.net_cents.to_numpy()
    n = group.max()+1

    def priced(price):
        adjusted = gains-price*costs
        best = np.zeros(n)
        np.maximum.at(best,group,adjusted)
        ids = np.flatnonzero((adjusted>0)&(adjusted==best[group]))
        ids = ids[np.unique(group[ids],return_index=True)[1]]
        return ids, float(best.sum()+budget*price)

    ids, bound = priced(0)
    if costs[ids].sum()<=budget:
        return x.loc[ids],bound
    low, high = 0.,float((gains/costs).max()+1)
    feasible = np.array([],dtype=int)
    for _ in range(48):
        price = (low+high)/2
        ids, upper = priced(price)
        bound = min(bound,upper)
        if costs[ids].sum()>budget:
            low = price
        else:
            high, feasible = price, ids
    left = budget-costs[feasible].sum()
    extra = []
    if left:
        used = set(group[feasible])
        for i in np.argsort(-gains/costs,kind="stable"):
            if group[i] not in used and costs[i]<=left:
                extra.append(i)
                used.add(group[i])
                left -= costs[i]
                if left==0:
                    break
    return x.loc[feasible.tolist()+extra],bound


def summary(name, picked, budget, bound=None):
    spend = int(picked.cost_cents.sum())
    require(spend<=budget and picked.customer_id.is_unique and (picked.net_cents>0).all(),
            "Infeasible allocation")
    net = float(picked.net_cents.sum())
    return dict(scenario=name,targets=len(picked),budget_cents=budget,spent_cents=spend,
                unused_cents=budget-spend,prevented=picked.prevented.sum(),
                retained_cents=picked.retained_cents.sum(),net_cents=net,
                roi=net/spend if spend else None,
                gap_bound_cents=None if bound is None else max(0.,bound-net))

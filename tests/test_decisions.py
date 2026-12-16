import json
from itertools import product

import numpy as np
import pandas as pd
import pytest

from retentioniq.decisions import CONFIG, exposure
from retentioniq.retention import allocate, offers, summary
from retentioniq.value import CUTOFF, SEGMENTS, value


def customers():
    return pd.DataFrame(dict(customer_id=[1,2], current_mrr_cents=[1000,2000],
        churn_probability=[.1,.2], cutoff=CUTOFF, as_of=CUTOFF,
        plan=["A","B"],region="West",risk_category="high",value_cents=[1000,5000],
        **{key:1 for key in SEGMENTS}))


def config():
    return json.loads(CONFIG.read_text())


def test_exposure_value_horizon():
    c = dict(months=2,margin=.5,monthly_survival=.8,annual_discount=.12)
    x = value(customers(),c)
    assert x.exposure_cents.tolist()==[100,400]
    assert x.horizon_end.eq("2026-01-30").all()
    assert x.future_margin_cents.iloc[0]==pytest.approx(500/1.12**(1/12)+400/1.12**(2/12))
    r = exposure(x)
    for key in ["plan","region","value_band","risk_category","population"]:
        assert r[r.dimension==key].exposure_cents.sum()==500
    assert x.value_cents.sum()==6000


@pytest.mark.parametrize("bad",[None,np.nan,-.1,1.01,np.inf,"0.4"])
def test_invalid_probability(bad):
    with pytest.raises(ValueError):
        value(customers().assign(churn_probability=bad),config())


def test_units_dates_and_duplicates():
    for change in (dict(as_of="2026-01-31"),dict(cutoff="2026-01-31"),
                   dict(current_mrr_cents=9.90),dict(customer_id=1)):
        with pytest.raises(ValueError):
            value(customers().assign(**change),config())


def test_net_and_budget():
    x = value(customers(),config())
    options = offers(x,config()["campaigns"])
    np.testing.assert_allclose(options.net_cents,
        options.churn_probability*options.effect*options.future_margin_cents-
        options.contact_cents-options.discount_cents)
    for b in [0,15,100,200,1000]:
        chosen,bound = allocate(options,b)
        report = summary("test",chosen,b,bound)
        groups = [[(0,0)]+list(zip(g.cost_cents,g.net_cents)) for _,g in options.groupby("customer_id")]
        optimum = max(sum(i[1] for i in choice) for choice in product(*groups)
                      if sum(i[0] for i in choice)<=b)
        assert report["net_cents"]==pytest.approx(optimum)
        assert report["spent_cents"]<=b and chosen.customer_id.is_unique
    assert allocate(offers(x,config()["campaigns"],0),10000)[0].empty
    with pytest.raises(ValueError):
        allocate(options,-1)


def test_multiple_choice_and_bound():
    x = pd.DataFrame({"customer_id":[1,1,2,3],"cost_cents":[8,5,5,1],"net_cents":[12,9,8,-1]})
    chosen,_ = allocate(x,10)
    assert chosen.net_cents.sum()==17 and chosen.customer_id.is_unique
    big = pd.concat([x.assign(customer_id=x.customer_id+3*i) for i in range(15)])
    first,bound = allocate(big,100)
    second,_ = allocate(big,100)
    pd.testing.assert_frame_equal(first,second)
    assert first.net_cents.sum()<=bound+1e-8 and first.cost_cents.sum()<=100
    assert first.customer_id.is_unique and (first.net_cents>0).all()
    assert allocate(big.assign(cost_cents=5),20)[0].net_cents.sum()==48


def test_fixed_vs_reoptimized(tmp_path,monkeypatch):
    from retentioniq import decisions
    x = value(customers(),config()).assign(model_version="test")
    monkeypatch.setattr(decisions,"load_customers",lambda root,settings:x.copy())
    results = decisions.run(output=tmp_path,budget_cents=100)
    stress = results["sensitivity"].query("effect_multiplier==0 and budget_multiplier==1")
    assert stress.query("scenario=='mixed'").net_cents.iloc[0]==0
    fixed = stress.query("scenario=='fixed_portfolio'").iloc[0]
    assert fixed.net_cents==-fixed.spent_cents<0
    assert results["recommendations"].customer_id.is_unique
    assert results["recommendations"].cost_cents.sum()==results["allocation"].spent_cents.sum()

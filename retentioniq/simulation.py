"""Fictional flat-rate service, billed in advance."""
import numpy as np
import pandas as pd
from faker import Faker


def simulate(size, seed, months):
    rng = np.random.default_rng(seed)
    fake = Faker("en_US")
    fake.seed_instance(seed)
    ids = np.arange(1, size + 1)
    start = rng.integers(0, max(1, len(months)-5), size)
    start[0] = 0
    channel = rng.choice(["organic", "paid", "partner", "referral"], size,
                         p=[.36, .31, .18, .15])
    annual = rng.random(size) < np.where(channel == "partner", .65, .23)
    renew = rng.random(size) < .88
    plan = rng.choice(3, size, p=[.55, .32, .13])
    prices = np.array([990, 1990, 3990])
    engagement = rng.normal(0, .8, size) + .25 * plan
    friction = rng.beta(2, 8, size)
    satisfaction = np.full(size, 4.)
    alive = np.ones(size, dtype=bool)
    tables = {}

    def add(table, **values):
        tables.setdefault(table, []).append(pd.DataFrame(values))

    add("customers", customer_id=ids, alias=[fake.first_name() for _ in ids],
        signup_date=months[start].strftime("%Y-%m-%d"),
        region=rng.choice(["Central", "East", "North", "North-East", "West"], size),
        age_group=rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], size),
        channel=channel)
    add("plans", plan_id=range(3), name=["Basic", "Plus", "Pro"], fee_cents=prices)
    add("subscriptions", customer_id=ids, plan_id=plan,
        contract=np.where(annual, "annual", "monthly"), auto_renew=renew.astype(int),
        method=rng.choice(["card", "GIRO", "wallet"], size))
    for t, month in enumerate(months):
        i = np.flatnonzero(alive & (start <= t))
        n = len(i)
        if not n:
            continue
        age = t - start[i]
        date = month.date().isoformat()
        dates = pd.date_range(month, periods=month.days_in_month).strftime("%Y-%m-%d").to_numpy()
        add("billing", customer_id=ids[i], month=date)
        failed = rng.random(n) < .02 + .09 * friction[i]
        unpaid = failed & (rng.random(n) < .23)
        for attempt, mask, declined in [(1, np.ones(n, bool), failed), (2, failed, unpaid)]:
            add("payments", customer_id=ids[i][mask], month=date, attempt=attempt,
                payment_date=dates[0 if attempt == 1 else 4],
                paid_cents=np.where(declined[mask], 0, prices[plan[i[mask]]]))

        outage = rng.random(n) < .015 + .12 * friction[i]
        add("interruptions", customer_id=ids[i][outage], month=date,
            event_date=dates[5], outage_minutes=rng.integers(10, 301, outage.sum()))
        issue = rng.random(n) < .04 + .4 * friction[i] + .42 * outage
        severe = rng.integers(1, 4, n)
        unresolved = issue & (rng.random(n) < .1 * severe)
        satisfaction[i] = np.clip(.7 * satisfaction[i] + 1.26 - .7 * outage
                                  - 1.3 * unresolved + rng.normal(0, .45, n), 1, 5)
        add("support_tickets", customer_id=ids[i][issue], month=date,
            created_date=dates[6], resolved_date=np.where(unresolved[issue], None, dates[9]),
            category=np.select([outage, failed], ["technical", "billing"], "product")[issue],
            severity=severe[issue], satisfaction=satisfaction[i][issue].round().astype(int))

        engagement[i] = (.92 * engagement[i] + rng.normal(.015, .35, n)
                         - .4 * outage - .25 * unresolved)
        propensity = 1 / (1 + np.exp(-engagement[i]))
        risk = (-4.3 + 2.7 * (.45 - propensity) + .45 * unresolved + .45 * failed
                + .55 * (age < 3) + .35 * (channel[i] == "paid") + .18 * plan[i]
                + .5 * (4 - satisfaction[i]) + .5 * (~renew[i])
                - .85 * (annual[i] & ((age + 1) % 12 != 0)))
        churn = unpaid | (rng.random(n) < 1 / (1 + np.exp(-risk)))
        last = np.where(churn, rng.integers(12, len(dates)+1, n), len(dates))
        days = rng.binomial(last, propensity)
        logins = days + rng.poisson(days * .7)
        add("usage_events", customer_id=ids[i], month=date, event_date=dates[last-1],
            active_days=days, logins=logins, minutes=rng.poisson(logins * 14))
        reason = np.select([unpaid, unresolved, propensity < .3],
                           ["nonpayment", "service", "low_use"], "value")
        add("cancellations", customer_id=ids[i][churn], month=date,
            cancelled=dates[last[churn]-1], reason=reason[churn])
        alive[i[churn]] = False
    return {name: pd.concat(parts, ignore_index=True) for name, parts in tables.items()}

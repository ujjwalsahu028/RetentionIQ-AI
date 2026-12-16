# Customer 360

Each row summarizes a customer signed up through as_of. Status and ever_churned use only effective exits through close. Tenure counts calendar days inclusive through cancellation or cutoff. Months served include the final partial month. Region, channel, plan, contract and method are fixed.

Payment attempts include retries. Successful payments and failures partition attempts. Historical value is cash collected. Average monthly cash divides by served months. Revenue share divides by total selected customer cash through cutoff. Current MRR is zero after exit.

Average logins and active days are per served month. Minutes, tickets and interruptions are lifetime totals through cutoff. Satisfaction averages observed ticket ratings only. Missing means unrated. Phase 1 has no explicit complaint field. Severity 3 tickets serve as a proxy, with frequency measured per served month.

The simple CLV scenario (scenario_value_cents) adds historical cash to 12 hypothetical future monthly fees weighted by survival 0.975 raised to months 1 through 12. Only active customers receive a future component. The 2.5% monthly exit assumption is illustrative. It assumes payment by every survivor, fixed prices, no reactivation, no discounting and no costs. This is a capped gross value scenario, not a measured loss or a fitted lifetime prediction.

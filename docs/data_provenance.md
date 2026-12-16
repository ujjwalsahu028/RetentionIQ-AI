# Data provenance

The customer warehouse is generated entirely by NumPy, pandas and Faker. No external customer records or prebuilt churn datasets are inputs. The default seed is 42. The CLI records generation dates, population counts, validation results and CSV SHA-256 hashes in quality.json.

## Simulation assumptions

Signups occur on month starts through the sixth-to-last month, with a first customer guaranteed at launch. All customers receive a fixed plan at SGD 9.90, 19.90 or 39.90 per month. Partner customers are more likely to choose annual terms. Annual plans are billed monthly and allow early exit with lower simulated departure probability outside renewal months. Manual renewal can succeed. There are no plan migrations or reactivations.

Latent friction increases the chance of outages, tickets and declines. An initial decline triggers one retry. A second decline ends service later that month. Other cancellations are stochastic. Persistent engagement and satisfaction change with random shocks and service problems. Early tenure, low engagement, manual renewal and dissatisfaction increase simulated risk. Reasons are assigned by priority and are not survey data. Usage is truncated at exit. Billing is not prorated. Events use scheduled days and cancellations fall on or after day 12. These choices are assumptions, not estimates of real Singapore behavior.

## Source register

Reviewed December 16, 2026.

- [IMDA, Total Mobile Phone Subscriptions (2024)](https://data.gov.sg/datasets/d_c2b4d1a2c9bfc5d0df58dd339d8121a0/view), under the [Singapore Open Data Licence](https://data.gov.sg/open-data-licence). The recorded public API request succeeded on December 16, 2026 and returned 100 monthly observations from January 1997 through April 2005. These historical market totals cannot establish customer-level churn or current pricing.
- Stripe documentation on [flat-rate and alternative pricing](https://docs.stripe.com/products-prices/pricing-models) and [payment retries and involuntary churn](https://docs.stripe.com/billing/revenue-recovery/smart-retries) was consulted for context only. No open redistribution license assumed. No automated collection from Stripe.

The optional market module checks robots.txt, respects crawl delays, requests a single API page and rejects redirects and HTML responses. It logs the API URL, UTC timestamp, attribution, license and status in data/external/market.jsonl. If access fails or is disallowed, the pipeline continues independently using only the assumptions above. Review terms before subsequent collection.

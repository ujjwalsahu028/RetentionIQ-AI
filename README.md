# RetentionIQ AI

[![Linux release validation](https://github.com/ujjwalsahu028/RetentionIQ-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/ujjwalsahu028/RetentionIQ-AI/actions/workflows/tests.yml)

**Which subscribers might leave in the next 30 days, how much recurring revenue is exposed, and who would qualify for outreach under a fixed budget?**

RetentionIQ is a Python and SQL portfolio project for a fictional Singapore subscription business. It follows 50,000 synthetic customers from January 2024 through December 2025. All profiles, events and campaign effects are simulated. No private customer data or prebuilt churn dataset is used.

![Executive overview showing the synthetic customer base, churn, revenue and exposure](docs/screenshots/overview.png)

## Business findings

| December 2025 | Result |
|---|---:|
| Active customers at close | 33,637 |
| Departures among 34,476 opening subscribers | 839 |
| Monthly churn / retention | 2.43% / 97.57% |
| Monthly recurring revenue | SGD 564,486.30 |
| Estimated exposure for one monthly fee | SGD 14,275.27 |

Exposure sums each active customer's fee times their 30-day risk estimate. January outcomes are unavailable. Under the default hypothetical campaign assumptions, a SGD 1,000 budget selects 1,851 customers at SGD 999.95 and yields SGD 2,378.59 in modeled net contribution. With zero response, the same allocation loses the entire spend. [Review the assumptions](docs/retention_strategy.md).

## Run the dashboard

Use Python 3.12 from the repository root. A clean checkout includes the verified compressed runtime. Startup unpacks the full portfolio into a private temporary directory and checks its contents. No API key, model fitting or dataset generation is required.

```bash
git clone https://github.com/ujjwalsahu028/RetentionIQ-AI.git
cd RetentionIQ-AI
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows use `.\.venv\Scripts\Activate.ps1` in PowerShell instead of the source command. Open [localhost:8501](http://localhost:8501) and select a workspace in the sidebar.

## Explore the eleven screens

- **Executive Overview, Customer 360, Churn Analytics and Customer Segmentation** cover customer histories, opening-base churn, ten breakdowns and overlapping business flags.
- **Machine Learning and Explainable AI** show candidate comparisons, calibration, model replay, permutation importance and individual log-odds contributions.
- **Revenue-at-Risk, Customer Lifetime Value and Retention Optimization** distinguish historical cash from discounted conditional margin and hypothetical campaign outcomes.
- **Reports and Data Quality and About the Project** provide downloadable CSVs, database checks and context.

![Individual risk explanation and global permutation importance](docs/screenshots/explainability.png)

[Mobile exposure screenshot](docs/screenshots/exposure-mobile.png) | [Dashboard guide](docs/dashboard_user_guide.md) | [Business findings](docs/business_insights.md)

## Architecture

| Layer | Implementation |
|---|---|
| Generation | NumPy, pandas and Faker, seed 42, nine related SQLite tables and CSV/Parquet exports |
| Analytics | SQL joins, rolling windows, month-end customer profiles, cohort censoring and pandas reconciliation |
| Modeling | 23 features, chronological and customer-disjoint splits, scikit-learn pipelines and optional XGBoost |
| Decisions | Discounted contribution, constrained campaign assignment and sensitivity analysis |
| Serving | Streamlit, Plotly, cached aggregates, read-only SQLite and fingerprint-verified skops replay |

[Data provenance](docs/data_provenance.md) | [KPI definitions](docs/kpi_definitions.md) | [Model methodology](docs/ml_methodology.md) | [Optimization](docs/optimization_methodology.md)

## What the model can support

Logistic regression led five candidates on validation average precision. The classification threshold of 3.23% was selected on validation F1. The held-out November 30 cohort contained 167 departures in 6,932 customers through December 30.

| Test metric | Logistic regression | Training-prior baseline |
|---|---:|---:|
| Average precision | 0.03936 | 0.02409 |
| ROC AUC | 0.56958 | 0.50000 |
| Brier score | 0.023458 | 0.023512 |
| Precision | 3.44% | 2.41% |
| Recall | 27.54% | 100% |

The top 347 scores captured 20 departures, or 2.39 times the overall rate. Discrimination remains weak, and the estimates have no separate calibration fit. The selected threshold produced 1,293 false positives and 46 true positives. One synthetic holdout cannot validate real-world risk, customer lifetime value or causal treatment effects. [Full evaluation](docs/model_evaluation.md).

## Verify or rebuild

```bash
python -m scripts.check_cloud
python -m pip install -r requirements-xgb.txt
python -m retentioniq.release --build --root data/release-001
```

Run the first command in a clean checkout. For the full suite, export the three environment values printed by your successful build in the same terminal, then run `python -m pytest -q -W error`. Use a fresh directory for each build. Serialized bytes can vary between builds even when outputs reproduce. Never load untrusted model files.

## Hosting

[Deployment guide](docs/cloud.md) covers Streamlit Community Cloud, Python 3.12, artifact verification, Linux CI and rollback. The app entry point is `app.py` on `main`. The public demo contains synthetic data only. It has no customer authentication, payment processing or outreach integration. Do not connect private records to this demo.

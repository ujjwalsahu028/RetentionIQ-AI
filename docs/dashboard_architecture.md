# Dashboard architecture

The Streamlit entry point is app.py. The sidebar routes requests to Python functions so only the selected section renders. The local theme uses a navy sidebar, teal accents and a light main workspace. Metric grids adapt to available width. Plotly handles hover details. Wide tables scroll within their containers.

## Data flow

- dashboard_data.py runs the existing Phase 2 mart SQL against SQLite read-only. It builds 360 region-plan-month totals and 8,020 churn category rows under data/dashboard. The builder checks the monthly series against the original export. Run it after every warehouse refresh. Reporting filters aggregate counts and cash before division. All current source groups have continuous service histories. Recheck calendar coverage for any new data source.
- dashboard_store.py reads Customer 360, decision customers, model scores and metadata. It checks population alignment, bands, one-to-one scores, exposure and artifact digest. File modification times form the cache key. Streamlit caches the portfolio, history, SHAP and quality checks with bounded entries. A selected customer query uses a bound SQLite ID. The browser never receives the warehouse or serialized model.
- dashboard_pages.py handles historical, customer, segment, evaluation and explanation screens. The monthly filter never rewrites model results. Test performance belongs to the November holdout. The December distribution and explanations apply only to active customers.
- dashboard_decisions.py calls Phase 4 exposure, offers, allocate and summary functions. Form submission batches simulation changes. The simulator is read-only and writes no campaign instructions to disk.
- dashboard_ui.py formats currency and fractions and renders native controls, static HTML cards and Plotly figures. Dynamic card text is escaped. CSV exports protect string headers and cells against spreadsheet formula prefixes. Numeric fields remain numeric. All identifiers are fictional.

## Model trust and operations

Normal rendering uses saved scores. Optional replay on Machine Learning verifies the separately pinned SHA-256 before loading the local skops artifact, rebuilds month-end features and checks every score. The adjacent metadata digest checks consistency only. After authorized local retraining the artifact bytes may change. Verify provenance and independently establish the new digest before setting RETENTIONIQ_MODEL_SHA256 in the server environment and restarting. Never authorize a digest solely because an untrusted download supplies it.

The app supports the validated December 2025 logistic bundle only. Errors fail closed with a refresh instruction. Keep inputs immutable while serving. Restart after code updates. For deployment, provision ignored artifacts securely, add authentication and access controls, review export permissions and benchmark concurrent sessions. No hosting or production authorization is included.

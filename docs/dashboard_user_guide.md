# Dashboard user guide

From the project root, use Python 3.12 and the repository virtual environment.

```powershell
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe -m retentioniq.dashboard_data
.\.venv312\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Open http://127.0.0.1:8501. The build step requires the existing default Phase 1 through Phase 4 outputs. For a clean checkout follow README.md in order. On phones, open the sidebar with the upper-left control. Return filters to All to clear the selection.

## Explore the workspace

1. **Executive Overview** tracks growth, opening-base churn, retention, recurring revenue and cash per served customer. Month, region and plan filter the charts and cards. The two forecasts appear only in December 2025.
2. **Customer 360** accepts a fictional ID or prefix. Choose among the first 100 matches. The subscription status filter includes former subscribers. Model scores apply to active accounts only.
3. **Churn Analytics** compares ten dimensions at month close. The first observed month has no opening population. Group sizes matter when interpreting differences.
4. **Customer Segmentation** displays overlapping flags within the selected group. Expand the definitions before adding filters. The new customer flag is empty at year end because simulated acquisition stopped earlier.
5. **Machine Learning** compares candidates on validation data, then shows held-out confusion counts, Brier score and calibration. Verify December scores on demand. The first replay can take several seconds.
6. **Explainable AI** displays global validation importance and individual SHAP log-odds contributions. These describe the fitted model and cannot justify causal claims.
7. **Revenue-at-Risk** multiplies eligible monthly fees by 30-day scores. The horizon ends January 30, 2026. Segment totals overlap. Exposure is hypothetical.
8. **Customer Lifetime Value** separates past receipts from a discounted contribution scenario conditional on renewal. Forward bands differ from the historical high-value segment.
9. **Retention Optimization** accepts SGD amounts and percent inputs. Limit eligibility using sidebar filters, campaign checkboxes, minimum risk and minimum discounted margin. Apply the form to compare a mixed campaign, risk-first selection and no intervention. The default flags determine campaign eligibility. Each selected person receives at most one hypothetical action. ROI is blank when spending is zero. Download the full ranked recommendations below the first 100 rows.
10. **Reports and Data Quality** checks SQLite integrity and row counts and provides full-population CSV downloads. Use section downloads for the current selection. Monetary columns named _cents are integer or expected SGD cents. Rates are fractions in CSV.
11. **About the Project** explains the workflow and synthetic-only scope.

No outreach, data edits or retraining occur in the browser. The simulator assumes relative risk reductions. A positive modeled benefit does not prove a real intervention would work.

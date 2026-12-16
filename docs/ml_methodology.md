# Phase 3 methodology

This research demonstration uses fictional customers and a known simulation. Predict first cancellation in (cutoff, cutoff + 30 days] among subscribers active at close. Training uses the Phase 1 SQLite warehouse. Validation and test eligibility and labels are reconciled to Phase 1 snapshots. December scoring reconciles active IDs to the unfiltered Phase 2 segment export. The final Customer 360 view contains outcomes and is excluded.

## Locked temporal holdout

| Split | Customer ID modulo 10 | Observation dates |
|---|---|---|
| Training | 0 through 5 | 2024-09-30, 2024-12-31, 2025-03-31, 2025-06-30 |
| Validation | 6 and 7 | 2025-09-30 |
| Test | 8 and 9 | 2025-11-30 |
| Unlabeled scoring | All eligible | 2025-12-31 |

IDs are sequential synthetic identifiers assigned independently of signup time. The modulo allocation prevents customer overlap across splits. A training customer may contribute multiple rows. Training snapshots are three months apart. The last training target closes July 30 and validation targets close October 30. Calendar months can overlap across groups, but no customer's history crosses a partition. This tests transfer to unseen customers at later dates. It does not establish stability across multiple future periods.

## Estimation and selection

Each candidate gets its own training-only ColumnTransformer. Numerical columns use training medians and standardization. Categorical columns use modal imputation and one-hot encoding with unknown levels ignored. No oversampling or class weights are used to preserve the observed outcome prior. Average precision, lift and a validation threshold address rare positives. Fixed candidate settings are in [models.py](../retentioniq/models.py). Tree depth, leaf size and boosting iterations constrain complexity. The seed is 42.

A single out-of-time validation set selects maximum average precision with lower Brier score as tie-breaker. Each candidate uses its validation F1-maximizing observed score threshold with inclusive comparison. F1 is illustrative and does not encode retention costs. The winner remains fitted on training only. After selection and serialization checks, only the winner and constant training prior are evaluated on test. No test-time tuning.

## Scoring and artifacts

The score function accepts a fitted pipeline, feature frame, version and optional medium and high boundaries. Default categories are low below 2.5%, medium from 2.5% to below 5%, high from 5%. These descriptive bands are separate from the classification threshold. Estimates are uncalibrated model outputs. They have no demonstrated real-world reliability.

Generated files stay under data/ml. Keep trusted SHA-256 fingerprints separately. Use load_verified only on locally produced artifacts with independently verified hashes. Never rely on a manifest supplied by an untrusted party. The loader checks bytes before reading skops types and rejects unlisted types. An XGBoost winner uses a native JSON estimator alongside skops preprocessing. Retrain when package versions change.

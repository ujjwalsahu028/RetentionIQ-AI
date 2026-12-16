# Phase 3 validation

The final local pytest run passed 21 tests with zero failures and warnings treated as errors. Checks include cutoff invariance, split separation, eligibility, missing values, unseen plans, repeat fitting, baseline ranking, probability bounds, band boundaries, tamper rejection and linear explanation additivity. A separate reload verified all 33,637 exported scores against fresh features and reconstructed them from the linear contributions.

The existing 16 tests passed before ML changes. SQLite integrity was OK, foreign-key checks returned no rows and the warehouse contained 604,931 billing months. The original three Phase 1 snapshots shared customers. Phase 3 therefore builds new split-specific histories from the same source.

| Partition | Rows | Positive outcomes |
|---|---:|---:|
| Training | 68,672 | 1,739 |
| Validation | 7,234 | 172 |
| Test | 6,932 | 167 |

The run checked for customer overlap across partitions and reconciled held-out labels and customer IDs to the Phase 1 snapshot files. Phase 2 active membership matched all 33,637 year-end scores. Counts were 20,941 low, 11,762 medium and 934 high. January 2026 outcomes are unobserved.

The initial artifact verification rejected the NumPy dtype used by the pipeline before test evaluation. The loader now explicitly permits this type and checks a trusted SHA-256 digest. The rerun matched validation AP for all five candidates and validated the reloaded pipeline against the fitted model before opening the test partition.

Generated artifacts in data/ml include snapshots.parquet, splits.csv, feature_definitions.md, pipeline.skops, metadata.json, validation.json, test.json, test_scores.csv, calibration.csv, scores.csv, logistic.csv, importance.csv, local.csv and linear_shap.parquet. Artifact IDs include a digest prefix and can change across serialization runs even when predictions reproduce.

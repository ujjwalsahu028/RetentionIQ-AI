# Community Cloud deployment

The public demo uses the checked-in deployment/portfolio.zip. Its 20,519,395 compressed bytes include all 20 runtime files, the manifest and feature definitions. The runtime files alone total 107,228,734 bytes. No model training, external downloads, Git LFS or release credentials are needed at startup. Raw training history and all temporary databases stay outside Git.

On a clean checkout the bootstrap checks the archive digest, copies only the expected members into a process-owned temporary directory, verifies the manifest, checks each file and pins the model separately. The Streamlit process reuses that directory. Cold restarts decompress once. Provide room for the archive, the extracted data and working memory. Keep only synthetic content public. Do not put secrets in the repository.

## Publish from the signed-in Streamlit workspace

1. Confirm the Linux validation job has passed on the intended commit. Sign in at [Community Cloud](https://share.streamlit.io/) with the repository owner account and authorize access to the repository.
2. Select **Create app** and the GitHub deployment option. Paste https://github.com/ujjwalsahu028/RetentionIQ-AI/blob/main/app.py or specify repository ujjwalsahu028/RetentionIQ-AI, branch main and file app.py.
3. In Advanced settings choose Python 3.12. Leave secrets and RETENTIONIQ environment variables unset for the packaged demo. Review the optional subdomain, then deploy.
4. Check the build logs, open the assigned URL in a signed-out browser and verify all eleven sections. Verify December scores from Machine Learning, check 33,637 active customers and SGD 564,486.30 MRR, download reports and verify the default SGD 999.95 allocation. Record the URL only after this succeeds.
5. Monitor resource usage in the host console. The full release builder belongs in CI or a trusted workstation. If resources run short, review caching or hosting capacity. Do not reduce the population or fabricate predictions.

## Maintenance

A configured RETENTIONIQ_DATA or a local data/quality.json takes precedence over the packaged demo. Keep development builds separate. Use the [offline runbook](deployment_readiness.md) for controlled builds. After training, package only the validated runtime plus manifest.json and ml/feature_definitions.md. Review the contents, update all three independent pins in retentioniq/runtime.py and rerun the clean checkout check. Never adopt hashes from an untrusted archive. Roll back with a reviewed revert of code and bundle together, preserving history.

For browser checks install Playwright and Edge separately and run python scripts/browser_audit.py against the local app. Historical audit records describe earlier checkpoints. This document supersedes the pre-publication artifact instructions for a clean Community Cloud checkout.

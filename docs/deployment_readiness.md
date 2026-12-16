# Release runbook

## Build once

Use a trusted, isolated build environment with CPython 3.12. Run from the repository root. Verify source control includes the package, SQL, configuration, Streamlit theme, app entry point, documentation, tests and requirements. Do not include local IDE files, credentials, virtual environments or generated data in source control.

```powershell
python -m venv .venv-audit
.\.venv-audit\Scripts\python.exe -m pip install --only-binary=:all: --no-compile -r requirements-xgb.txt
.\.venv-audit\Scripts\python.exe -m pip check
.\.venv-audit\Scripts\python.exe -m retentioniq.release --build --root data/release-001
```

The full comparison requires XGBoost. The base requirements support the serving app with the selected logistic model. The build creates a previously absent directory. It executes simulation, SQL reporting, training, campaign selection, dashboard aggregation and full-data verification. A failed build is not a release. Investigate the error and use a new directory on retry. No background training runs on web requests.

Record the three final lines of a successful build in a trusted release record. Different serializations can change the model digest, even with identical scores. Never copy trust pins from an unverified model or manifest.

## Test the full build

Set process environment values from that record, substituting the actual absolute path and both independently retained digests.

```powershell
$env:RETENTIONIQ_DATA = 'C:\path\to\data\release-001'
$env:RETENTIONIQ_MODEL_SHA256 = '<model digest printed by your build>'
$env:RETENTIONIQ_MANIFEST_SHA256 = '<manifest digest printed by your build>'
.\.venv-audit\Scripts\python.exe -m retentioniq.release
.\.venv-audit\Scripts\python.exe -m pytest -q -W error
.\.venv-audit\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

The offline verification command and the tests need the full build tree. Bare Streamlit cache warnings during command-line verification are expected. Check the local health endpoint, open the overview, verify predictions and test downloads. For optional browser QA use a separate test environment with Playwright 1.55 and Edge installed.

```powershell
.\.venv312\Scripts\python.exe -m pip install playwright==1.55.0
.\.venv312\Scripts\python.exe scripts/browser_audit.py --port 8501
```

## Future serving environment

1. Package the reviewed source with the approved manifest.json and exactly the 20 runtime files it lists, preserving subdirectories. The December audit measured 107,228,734 bytes before the manifest. The application also uses docs/customer_segmentation.md from the source tree. Do not upload the audit scratch directory, test screenshots, virtual environments or unrelated raw files.
2. Choose a host supporting a prebuilt image or private read-only artifact mount. Install the tested dependencies, select Python 3.12 and point RETENTIONIQ_DATA at the immutable release root. Configure both fingerprints outside that directory. If the target cannot provision artifacts before startup, block publication until a compatible build or mount path is available.
3. Use app.py as the Streamlit entry point. Supply the platform's network binding only behind approved authentication, TLS and export controls. Keep the working directory at the repository root for theme discovery. Do not expose the development server directly.
4. Verify both health and application content. HTTP health alone does not validate the dataset. Run browser smoke checks and concurrent-user tests on the target. Require all tests with data present. A checkout-only test run skips data-dependent checks. Existing GitHub CI has not been run for this audit.
5. Promote a whole release together with both pins. Restart workers to refresh caches. Roll back by restoring the previous immutable release and matching pins. Do not change files in place.

Deployment was not performed. Only Windows local execution was tested. Platform-specific dependency resolution, identity controls, TLS, memory limits, concurrent sessions and public hosting remain unverified.

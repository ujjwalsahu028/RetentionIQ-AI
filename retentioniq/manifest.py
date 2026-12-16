"""Deployment-only integrity checks. Digest pins are provided outside the data directory."""
from hashlib import file_digest, sha256
import json

from .validation import require

FILES = tuple(f"{folder}/{name}" for folder,names in {
    "dashboard":"totals.parquet groups.parquet",
    "ml":"metadata.json pipeline.skops validation.json test.json scores.csv linear_shap.parquet importance.csv calibration.csv",
    "analytics":"customer_360.csv customer_segments.csv monthly_kpis.csv churn_breakdowns.csv",
    "decisions":"comparison.csv scenario.json customers.csv exposure.csv"
}.items() for name in names.split())+("synthetic.sqlite","quality.json")


def hashes(root):
    result={}
    for name in FILES:
        with (root/name).open("rb") as stream:
            result[name]=file_digest(stream,"sha256").hexdigest()
    return result


def write_manifest(root):
    payload=json.dumps(hashes(root),sort_keys=True,indent=2).encode()
    (root/"manifest.json").write_bytes(payload)
    return sha256(payload).hexdigest()


def check_manifest(root,expected):
    payload=(root/"manifest.json").read_bytes()
    require(bool(expected) and sha256(payload).hexdigest()==expected,"Unverified manifest")
    require(json.loads(payload)==hashes(root),"Mixed or damaged release")

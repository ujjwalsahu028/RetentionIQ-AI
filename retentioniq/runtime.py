"""Provision the audited synthetic demo without downloads, training or source writes."""
from functools import lru_cache
from hashlib import file_digest
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .manifest import FILES, check_manifest
from .validation import require

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "deployment/portfolio.zip"
ARCHIVE_SHA = "9e6e4a742fe830f4110c2c0445b1caafed88dce8fcb9315eaedffc9e9cc0258b"
MANIFEST_SHA = "0cf2fd54583c8b59a4f8a783a041e47eb2d852c76afbb9491b027e61e1eaded9"
MODEL_SHA = "939d6c09c4df3a542ef047298df84aae4525b6ec2622e634f432dce1d676609a"


def unpack(archive, destination):
    paths = (*FILES, "manifest.json", "ml/feature_definitions.md")
    with archive.open("rb") as f:
        require(file_digest(f, "sha256").hexdigest() == ARCHIVE_SHA, "Unexpected archive digest")
        f.seek(0)
        with ZipFile(f) as z:
            require(sorted(z.namelist()) == sorted(paths), "Unexpected archive members")
            for name in paths:
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with z.open(name) as src, path.open("xb") as out:
                    shutil.copyfileobj(src, out)
    check_manifest(destination, MANIFEST_SHA)
    with (destination / "ml/pipeline.skops").open("rb") as f:
        require(file_digest(f, "sha256").hexdigest() == MODEL_SHA, "Unexpected model digest")


@lru_cache(maxsize=1)
def packaged():
    directory = TemporaryDirectory(prefix="retentioniq-")
    try:
        unpack(ARCHIVE, Path(directory.name))
    except Exception:
        directory.cleanup()
        raise
    return directory


def configure():
    # Run before importing any dashboard modules. A configured release takes precedence.
    if os.environ.get("RETENTIONIQ_DATA") or (ROOT / "data/quality.json").exists():
        return
    directory = packaged()
    os.environ.setdefault("RETENTIONIQ_MANIFEST_SHA256", MANIFEST_SHA)
    os.environ.setdefault("RETENTIONIQ_MODEL_SHA256", MODEL_SHA)
    os.environ["RETENTIONIQ_DATA"] = directory.name

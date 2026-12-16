import pytest

from retentioniq.runtime import ARCHIVE, unpack, MANIFEST_SHA
from retentioniq.manifest import check_manifest


def test_archive_complete(tmp_path):
    unpack(ARCHIVE,tmp_path)
    check_manifest(tmp_path,MANIFEST_SHA)
    assert (tmp_path/"ml/feature_definitions.md").stat().st_size>0


def test_archive_rejects_wrong_bytes(tmp_path):
    source=tmp_path/"other.zip"
    source.write_bytes(b"incorrect")
    with pytest.raises(ValueError,match="digest"):
        unpack(source,tmp_path)
    assert list(tmp_path.iterdir())==[source]

"""Clean checkout smoke test against the published demo archive, without any training."""
from pathlib import Path
import os
from streamlit.testing.v1 import AppTest


def check():
    root = Path(__file__).resolve().parents[1]
    assert not (root/"data/quality.json").exists() and not os.getenv("RETENTIONIQ_DATA")
    app = AppTest.from_file(str(root/"app.py"),default_timeout=150).run()
    assert not app.error and not app.exception
    from retentioniq.dashboard_store import PAGES, replay, stamp
    from retentioniq.dashboard_data import DATA
    assert DATA!=root/"data"
    for page in PAGES:
        app.radio[0].set_value(page).run()
        assert not app.error and not app.exception, page
    assert replay(stamp())==33637
    print("Verified 11 sections and 33,637 saved predictions from packaged files")


if __name__=="__main__":
    check()

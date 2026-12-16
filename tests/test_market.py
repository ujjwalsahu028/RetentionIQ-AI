import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch


from retentioniq.market import collect


class PhaseOne(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    @patch("retentioniq.market.fetch", return_value="User-agent: *\nDisallow: /api/")
    def test_denied(self, fetch):
        self.assertEqual(collect(self.root)["status"], "blocked")
        fetch.assert_called_once()

    @patch("retentioniq.market.time.sleep")
    @patch("retentioniq.market.fetch")
    def test_public_sample(self, fetch, sleep):
        row = {"month": "2020-01", "total_mobile_subscription": "123"}
        fetch.side_effect = ["User-agent: *\nAllow: /", json.dumps(
            {"success": True, "result": {"records": [row]}})]
        self.assertEqual(collect(self.root)["records"][0]["subscriptions"], 123)
        sleep.assert_called_once()

    @patch("retentioniq.market.fetch", side_effect=ValueError("HTTP 429"))
    def test_failure_logged(self, fetch):
        collect(self.root)
        report = json.loads((self.root / "market.jsonl").read_text())
        self.assertEqual(report["status"], "failed")
        self.assertIn("429", report["error"])

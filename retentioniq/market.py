"""Optional one-page sample from Singapore's public data API."""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

HOST = "https://data.gov.sg"
DATASET = "d_c2b4d1a2c9bfc5d0df58dd339d8121a0"
URL = f"{HOST}/api/action/datastore_search?resource_id={DATASET}&limit=100"
AGENT = "RetentionIQResearch/1.0"


def fetch(url):
    response = requests.get(url, headers={"User-Agent": AGENT}, timeout=15,
                            allow_redirects=False)
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code}")
    if "html" in response.headers.get("Content-Type", "").lower():
        title = BeautifulSoup(response.content, "html.parser").title
        raise ValueError("Unexpected HTML" + (" with page title" if title else ""))
    return response.text


def collect(folder=Path("data/external")):
    folder.mkdir(parents=True, exist_ok=True)
    report = dict(source=URL, catalogue=f"{HOST}/datasets/{DATASET}/view",
                  attribution="IMDA, Total Mobile Phone Subscriptions (2024)",
                  license="Singapore Open Data Licence",
                  license_url=f"{HOST}/open-data-licence",
                  accessed=datetime.now(timezone.utc).isoformat(), status="failed",
                  stage="robots")
    try:
        rules = RobotFileParser()
        rules.parse(fetch(HOST + "/robots.txt").splitlines())
        if not rules.can_fetch(AGENT, URL):
            report["status"] = "blocked"
        else:
            report["stage"] = "api"
            rate = rules.request_rate(AGENT)
            time.sleep(max(2, rules.crawl_delay(AGENT) or 0, rate.seconds if rate else 0))
            payload = json.loads(fetch(URL))
            if payload["success"] is not True:
                raise ValueError("API returned failure")
            rows = []
            for item in payload["result"]["records"]:
                month = item["month"]
                count = int(item["total_mobile_subscription"])
                if not re.fullmatch(r"\d{4}-(0[1-9]|1[012])", month) or count < 0:
                    raise ValueError("Invalid aggregate")
                rows.append(dict(month=month, subscriptions=count))
            report.update(status="collected" if rows else "empty", records=rows)
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        report["error"] = str(exc)
    with (folder / "market.jsonl").open("a", encoding="utf8") as log:
        print(json.dumps(report), file=log)
    return report


if __name__ == "__main__":
    print(collect()["status"])

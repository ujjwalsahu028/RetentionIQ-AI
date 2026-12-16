"""Build and validate a synthetic subscription warehouse."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .simulation import simulate
from .features import snapshot
from .validation import validate, require

ROOT = Path(__file__).parent


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export(frame, folder, name):
    frame.to_csv(folder / f"{name}.csv", index=False)
    frame.to_parquet(folder / f"{name}.parquet", index=False)


def build(output=Path("data"), size=50000, seed=42, start="2024-01-01", end="2025-12-31"):
    first, last = pd.Timestamp(start), pd.Timestamp(end)
    months = pd.date_range(first, last, freq="MS")
    require(size>0 and first.is_month_start and last.is_month_end and len(months)>=5,
            "Use a positive size and at least five whole calendar months")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    tables = simulate(size, seed, months)
    with TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        raw, processed = stage / "raw", stage / "processed"
        raw.mkdir()
        processed.mkdir()
        dictionary = ["# RetentionIQ data dictionary", "", "All data is synthetic. See docs/data_architecture.md for units and null semantics.", ""]
        with closing(sqlite3.connect(stage / "synthetic.sqlite")) as db:
            db.execute("PRAGMA cache_size=-131072")
            db.execute("PRAGMA synchronous=OFF")
            db.executescript((ROOT / "schema.sql").read_text())
            for name, frame in tables.items():
                frame.to_sql(name, db, if_exists="append", index=False)
                export(frame, raw, name)
                require(db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]==len(frame), name)
                dictionary.extend([f"## {name}", "", "| Field | SQLite type | Key position |",
                                   "|---|---|---|"])
                for _, field, kind, _, _, pk in db.execute(f"PRAGMA table_info({name})"):
                    dictionary.append(f"| {field} | {kind} | {pk or '-'} |")
                dictionary.append("")
            db.executescript((ROOT / "kpis.sql").read_text())
            db.execute("ANALYZE")
            cutoffs = pd.date_range(end=last-pd.Timedelta(days=30), periods=3, freq="ME")
            snapshots = pd.concat([snapshot(db, d) for d in cutoffs], ignore_index=True)
            monthly, cohorts = validate(db, tables, months, snapshots)
            customers = pd.read_sql_query("SELECT * FROM customer_360 ORDER BY customer_id", db)
            require(customers.status.eq("cancelled").sum()==len(tables["cancellations"]), "status")
            for name, frame in dict(customer_360=customers, snapshots=snapshots,
                                    monthly_kpis=monthly, cohort_retention=cohorts).items():
                export(frame, processed, name)
                dictionary.extend([f"## {name}", "", ", ".join(frame.columns), ""])
        (stage / "data_dictionary.md").write_text("\n".join(dictionary), encoding="utf8")
        report = dict(source="synthetic only", seed=seed, start=start, end=end,
                      counts={k:len(v) for k,v in tables.items()},
                      checks="SQLite integrity, foreign keys, invoice dates, labels and SQL reconciliation passed",
                      months_checked=len(monthly), cohort_cells=len(cohorts),
                      closing=json.loads(monthly.iloc[-1].to_json(double_precision=14)),
                      labels=snapshots.groupby("cutoff").churn_30d.agg(["size","sum","mean"]).to_dict("index"),
                      sha256={f.relative_to(stage).as_posix(): digest(f)
                              for f in sorted(stage.rglob("*.csv"))})
        (stage / "quality.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        for f in stage.rglob("*"):
            if f.is_file():
                dest = output / f.relative_to(stage)
                dest.parent.mkdir(exist_ok=True)
                f.replace(dest)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="2025-12-31")
    parser.add_argument("--output", type=Path, default=Path("data"))
    print(json.dumps(build(**vars(parser.parse_args())), indent=2))

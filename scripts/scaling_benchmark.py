"""Measure how import and the main analysis steps scale with order volume.

Replicates the transactional Olist tables (orders, customers, items, payments,
reviews) N times with suffixed IDs, keeps the product and seller catalogs
fixed, imports each copy with the normal pipeline and times each step.

    python scripts/scaling_benchmark.py <olist-csv-dir> [--factors 1 2 5 10]

No model is called: the sales question runs through the offline planner, so the
timings cover the local steps only (import, compiled SQL, statistics, skills).
"""

import argparse
import json
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commerce import skills, stats  # noqa: E402
from commerce.agent import ask  # noqa: E402
from commerce.data import build_db  # noqa: E402

# Table -> ID columns that must stay unique (or joined) across copies.
REPLICATED = {
    "orders": ["order_id", "customer_id"],
    "customers": ["customer_id", "customer_unique_id"],
    "order_items": ["order_id"],
    "order_payments": ["order_id"],
    "order_reviews": ["review_id", "order_id"],
}
FIXED = ["products", "sellers"]
QUESTION = "Show the top 10 product categories by item revenue in 2018."
WINDOW = ("2016-01-01", "2019-01-01")
BUDGET_MS = 2000


def scaled_copy(source: Path, target: Path, factor: int):
    """Write a CSV directory holding `factor` copies of the transactional rows."""
    target.mkdir(parents=True)
    with duckdb.connect() as con:
        for table, ids in REPLICATED.items():
            name = f"olist_{table}_dataset.csv"
            suffixed = ", ".join(
                f"CASE WHEN k = 0 THEN {c} ELSE {c} || '-' || k END AS {c}" for c in ids
            )
            con.execute(
                f"""COPY (SELECT src.* REPLACE ({suffixed})
                    FROM read_csv('{source / name}', all_varchar=true, header=true) src,
                         range({factor}) copies(k))
                    TO '{target / name}' (HEADER, DELIMITER ',')"""
            )
    for table in FIXED:
        name = f"olist_{table}_dataset.csv"
        shutil.copyfile(source / name, target / name)
    translation = source / "product_category_name_translation.csv"
    if translation.exists():
        shutil.copyfile(translation, target / translation.name)


def median_ms(step, repeats):
    """Median wall time in ms, or the failure status if the step fails."""
    samples = []
    for _ in range(repeats):
        started = time.perf_counter()
        try:
            step()
        except RuntimeError as failure:
            return f"failed: {failure}"
        samples.append((time.perf_counter() - started) * 1000)
    return round(statistics.median(samples), 1)


def measure(source: Path, factor: int, repeats: int):
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        csv_dir, db = work / "csv", work / "scaled.duckdb"
        scaled_copy(source, csv_dir, factor)
        started = time.perf_counter()
        audit = build_db(csv_dir, db, "olist")
        import_s = round(time.perf_counter() - started, 2)

        def sales():
            # Past the worker's 128 MB memory limit the agent returns an error
            # status. Record that as a result instead of stopping the run.
            reply = ask(db, QUESTION, mode="demo")
            if reply["status"] != "ok" or len(reply["table"]) != 10:
                raise RuntimeError(reply["status"])

        return {
            "factor": factor,
            "orders": audit["files"]["orders"]["rows"],
            "order_items": audit["files"]["order_items"]["rows"],
            "database_mb": round(db.stat().st_size / 1e6, 1),
            "import_s": import_s,
            "sales_ranking_ms": median_ms(sales, repeats),
            "delivery_comparison_ms": median_ms(lambda: stats.investigate(db), repeats),
            "seller_scorecard_ms": median_ms(
                lambda: skills.run(db, "merchant-score", *WINDOW), repeats
            ),
            "repurchase_ms": median_ms(
                lambda: skills.run(db, "retention", *WINDOW), repeats
            ),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_dir", type=Path)
    parser.add_argument("--factors", type=int, nargs="+", default=[1, 2, 5, 10])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path)
    options = parser.parse_args()
    results = [measure(options.csv_dir, f, options.repeats) for f in options.factors]
    report = {"budget_ms": BUDGET_MS, "repeats": options.repeats, "results": results}
    print(json.dumps(report, indent=2))
    if options.output:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

"""Load the validated Elliptic subset into PostgreSQL (Option C — SQL comparison).

Reuses the ingestion pipeline (src/ingestion) so PostgreSQL receives exactly
the same records as Neo4j: same subset, same normalized labels, same
165-feature order.

Usage (from the repository root, with the PostgreSQL service running):
    python -m src.sql_comparison.load_postgres
    python -m src.sql_comparison.load_postgres --start-step 1 --end-step 10
    python -m src.sql_comparison.load_postgres --replace   # empty the two tables first

Credentials come from .env: PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD.
"""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from src.ingestion.preprocess import (
    load_elliptic_data,
    normalize_classifications,
    prepare_relationship_records,
    prepare_transaction_records,
    select_time_step_subset,
)
from src.ingestion.validate import validate_relationships, validate_transactions

DATA_DIR = Path("data/raw/elliptic")
SCHEMA_FILE = Path("sql_comparison/schema.sql")
RESULTS_FILE = Path("docs/evidence/postgres-ingestion-results.json")

# Known counts for the development subset (dataset-exploration.md, PR #12).
EXPECTED_DEV_SUBSET = {"transactions": 58097, "relationships": 71732}


def connect() -> psycopg.Connection:
    password = os.getenv("PG_PASSWORD")
    if not password:
        raise RuntimeError("PG_PASSWORD is not set. Add it to your .env file.")
    return psycopg.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=int(os.getenv("PG_PORT", "5432")),
        dbname=os.getenv("PG_DB", "chaintrace"),
        user=os.getenv("PG_USER", "chaintrace"),
        password=password,
    )


def get_counts(conn: psycopg.Connection) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM transactions")
        transactions = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM tx_flow")
        relationships = cur.fetchone()[0]
        cur.execute(
            "SELECT classification, count(*) FROM transactions "
            "GROUP BY classification ORDER BY classification"
        )
        by_class = {label: n for label, n in cur.fetchall()}
    return {
        "transactions": transactions,
        "relationships": relationships,
        "classification_counts": by_class,
    }


def copy_transactions(conn: psycopg.Connection, records: list[dict]) -> None:
    with conn.cursor() as cur:
        with cur.copy(
            "COPY transactions (tx_id, classification, time_step, features) FROM STDIN"
        ) as copy:
            for r in records:
                copy.write_row(
                    (r["tx_id"], r["classification"], r["time_step"], r["features"])
                )


def copy_relationships(conn: psycopg.Connection, records: list[dict]) -> None:
    with conn.cursor() as cur:
        with cur.copy("COPY tx_flow (src_tx_id, dst_tx_id) FROM STDIN") as copy:
            for r in records:
                copy.write_row((r["source_id"], r["target_id"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start-step", type=int, default=1)
    parser.add_argument("--end-step", type=int, default=10)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Empty transactions and tx_flow before loading (only these two tables).",
    )
    args = parser.parse_args()

    load_dotenv(dotenv_path=".env")

    print("=== ChainTrace PostgreSQL Ingestion ===")
    print(f"\nLoading Elliptic dataset from {args.data_dir} ...")
    classes, features, edges = load_elliptic_data(args.data_dir)
    normalized = normalize_classifications(classes)

    print(f"Selecting time steps {args.start_step}-{args.end_step} ...")
    sub_classes, sub_features, sub_edges = select_time_step_subset(
        normalized, features, edges,
        start_step=args.start_step, end_step=args.end_step,
    )

    print("Validating selected data (same checks as the Neo4j pipeline) ...")
    valid_ids = set(sub_features["txId"])
    tx_summary = validate_transactions(sub_classes, sub_features)
    rel_summary = validate_relationships(sub_edges, valid_ids)

    if (args.start_step, args.end_step) == (1, 10):
        assert tx_summary["transactions"] == EXPECTED_DEV_SUBSET["transactions"]
        assert rel_summary["relationships"] == EXPECTED_DEV_SUBSET["relationships"]

    print("Preparing records ...")
    tx_records = prepare_transaction_records(sub_classes, sub_features)
    rel_records = prepare_relationship_records(sub_edges, valid_ids)

    with connect() as conn:
        print("\nCreating schema if needed ...")
        conn.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
        conn.commit()

        before = get_counts(conn)
        print("Existing table counts:", before)
        if before["transactions"] or before["relationships"]:
            if not args.replace:
                raise RuntimeError(
                    "Tables already contain data. Rerun with --replace to empty "
                    "transactions and tx_flow before loading."
                )
            print("--replace: emptying transactions and tx_flow ...")
            conn.execute("TRUNCATE tx_flow, transactions")
            conn.commit()

        print("\nLoading transactions (COPY) ...")
        t0 = time.perf_counter()
        copy_transactions(conn, tx_records)
        conn.commit()
        t_nodes = time.perf_counter() - t0

        print("Loading relationships (COPY) ...")
        t0 = time.perf_counter()
        copy_relationships(conn, rel_records)
        conn.commit()
        t_edges = time.perf_counter() - t0

        print("Updating planner statistics (ANALYZE) ...")
        t0 = time.perf_counter()
        conn.execute("ANALYZE transactions")
        conn.execute("ANALYZE tx_flow")
        conn.commit()
        t_analyze = time.perf_counter() - t0

        after = get_counts(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT version()")
            pg_version = cur.fetchone()[0]
            cur.execute(
                "SELECT relname, pg_total_relation_size(oid) FROM pg_class "
                "WHERE relname IN ('transactions', 'tx_flow') ORDER BY relname"
            )
            sizes = {name: size for name, size in cur.fetchall()}

    expected_classes = {k: int(v) for k, v in tx_summary["classification_counts"].items()}
    checks = {
        "transactions_match": after["transactions"] == tx_summary["transactions"],
        "relationships_match": after["relationships"] == rel_summary["relationships"],
        "classification_counts_match": after["classification_counts"] == expected_classes,
    }

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "postgres_version": pg_version,
        "time_steps": [args.start_step, args.end_step],
        "method": "COPY via psycopg 3, schema with PK/FK/CHECK and incoming-flow index",
        "timings_seconds": {
            "transactions": round(t_nodes, 3),
            "relationships": round(t_edges, 3),
            "analyze": round(t_analyze, 3),
            "total": round(t_nodes + t_edges + t_analyze, 3),
        },
        "counts": after,
        "table_sizes_bytes": sizes,
        "checks": checks,
    }

    print("\n=== Ingestion Results ===")
    print(json.dumps(results, indent=2))

    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_FILE.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved results to {RESULTS_FILE}")

    if not all(checks.values()):
        raise RuntimeError(f"Verification failed: {checks}")
    print("\nPASS — PostgreSQL subset loaded and verified.")


if __name__ == "__main__":
    main()

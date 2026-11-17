
"""Run the validated ChainTrace development-subset ingestion."""

import os
from pathlib import Path

from dotenv import load_dotenv

from src.ingestion.preprocess import (
    load_elliptic_data,
    normalize_classifications,
    select_time_step_subset,
    prepare_transaction_records,
    prepare_relationship_records,
)
from src.ingestion.validate import (
    validate_transactions,
    validate_relationships,
)
from src.ingestion.load_neo4j import (
    create_driver,
    get_graph_counts,
    ingest_records,
)


DATA_DIR = Path("data/raw/elliptic")

EXPECTED_TRANSACTIONS = 58097
EXPECTED_RELATIONSHIPS = 71732

BATCH_SIZE = 1000


def main():
    load_dotenv(dotenv_path=".env")

    database = os.getenv("NEO4J_DATABASE", "neo4j")

    print("=== ChainTrace Neo4j Development Ingestion ===")

    print("\nLoading Elliptic dataset...")
    classes, features, edges = load_elliptic_data(DATA_DIR)

    normalized = normalize_classifications(classes)

    print("Selecting time steps 1–10...")
    sub_classes, sub_features, sub_edges = select_time_step_subset(
        normalized,
        features,
        edges,
        start_step=1,
        end_step=10,
    )

    print("Validating selected data...")
    tx_summary = validate_transactions(sub_classes, sub_features)
    rel_summary = validate_relationships(
        sub_edges,
        set(sub_features["txId"]),
    )

    assert tx_summary["transactions"] == EXPECTED_TRANSACTIONS
    assert rel_summary["relationships"] == EXPECTED_RELATIONSHIPS

    print("Preparing Neo4j records...")
    transaction_records = prepare_transaction_records(
        sub_classes,
        sub_features,
    )
    relationship_records = prepare_relationship_records(
        sub_edges,
        set(sub_features["txId"]),
    )

    with create_driver() as driver:
        driver.verify_connectivity()

        before = get_graph_counts(driver, database)

        print("\nExisting database counts:", before)

        if before != {"transactions": 0, "relationships": 0}:
            raise RuntimeError(
                "Database contains existing Transaction/FLOW_TO records. "
                "Refusing initial ingestion to avoid mixing datasets."
            )

        print("\nStarting batch ingestion...")

        result = ingest_records(
            driver,
            database,
            transaction_records,
            relationship_records,
            batch_size=BATCH_SIZE,
        )

        after = get_graph_counts(driver, database)

        print("\n=== Ingestion Results ===")
        print("Elapsed seconds:", result["elapsed_seconds"])
        print("Node batches:", result["node_batches"])
        print(
            "Relationship batches:",
            result["relationship_batches"],
        )
        print("Database counts:", after)

        if after["transactions"] != EXPECTED_TRANSACTIONS:
            raise RuntimeError("Unexpected imported transaction count.")

        if after["relationships"] != EXPECTED_RELATIONSHIPS:
            raise RuntimeError("Unexpected imported relationship count.")

        print("\nPASS — Development subset imported successfully!")


if __name__ == "__main__":
    main()

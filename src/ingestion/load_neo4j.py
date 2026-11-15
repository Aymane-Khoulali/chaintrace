
"""Neo4j batch ingestion utilities for ChainTrace."""

import os
from time import perf_counter

from dotenv import load_dotenv
from neo4j import GraphDatabase

from .preprocess import iter_batches


TRANSACTION_QUERY = """
UNWIND $rows AS row
MERGE (t:Transaction {tx_id: row.tx_id})
SET t.classification = row.classification,
    t.time_step = row.time_step,
    t.features = row.features
"""

RELATIONSHIP_QUERY = """
UNWIND $rows AS row
MATCH (source:Transaction {tx_id: row.source_id})
MATCH (target:Transaction {tx_id: row.target_id})
MERGE (source)-[:FLOW_TO]->(target)
"""


def create_driver():
    """Connect to Neo4j using credentials from the local .env file."""

    load_dotenv(dotenv_path=".env")

    return GraphDatabase.driver(
        os.environ["NEO4J_URI"],
        auth=(
            os.environ["NEO4J_USERNAME"],
            os.environ["NEO4J_PASSWORD"],
        ),
    )


def ensure_transaction_constraint(driver, database="neo4j"):
    """Create the transaction ID uniqueness constraint if absent."""

    query = """
    CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
    FOR (t:Transaction)
    REQUIRE t.tx_id IS UNIQUE
    """

    with driver.session(database=database) as session:
        session.run(query).consume()


def _write_batch(tx, query, rows):
    """Execute one parameterized batch in a transaction."""

    tx.run(query, rows=rows).consume()


def verify_relationship_endpoints(
    driver,
    database,
    relationship_records,
):
    """Reject relationships whose endpoints are absent from Neo4j."""

    endpoint_ids = {
        record[key]
        for record in relationship_records
        for key in ("source_id", "target_id")
    }

    if not endpoint_ids:
        return

    query = """
    UNWIND $ids AS tx_id
    OPTIONAL MATCH (t:Transaction {tx_id: tx_id})
    WITH tx_id, t
    WHERE t IS NULL
    RETURN count(*) AS missing_count
    """

    missing_count = 0

    with driver.session(database=database) as session:
        for batch in iter_batches(sorted(endpoint_ids), 1000):
            result = session.run(query, ids=batch)
            missing_count += result.single()["missing_count"]

    if missing_count:
        raise ValueError(
            f"Cannot ingest relationships: "
            f"{missing_count} transaction endpoints are missing."
        )


def get_graph_counts(driver, database="neo4j"):
    """Return current Transaction and FLOW_TO relationship counts."""

    with driver.session(database=database) as session:
        nodes = session.run(
            """
            MATCH (t:Transaction)
            RETURN count(t) AS total
            """
        ).single()["total"]

        relationships = session.run(
            """
            MATCH (:Transaction)-[r:FLOW_TO]->(:Transaction)
            RETURN count(r) AS total
            """
        ).single()["total"]

    return {
        "transactions": nodes,
        "relationships": relationships,
    }


def ingest_records(
    driver,
    database,
    transaction_records,
    relationship_records,
    batch_size=1000,
):
    """Ingest transaction nodes first, then directed relationships."""

    if not isinstance(batch_size, int) or isinstance(batch_size, bool):
        raise ValueError("Batch size must be a positive integer.")

    if batch_size <= 0:
        raise ValueError("Batch size must be a positive integer.")

    start = perf_counter()

    node_batches = 0
    relationship_batches = 0

    # Step 1: Ensure transaction identifiers are unique.
    ensure_transaction_constraint(driver, database)

    # Step 2: Insert or update transaction nodes in batches.
    with driver.session(database=database) as session:
        for batch in iter_batches(transaction_records, batch_size):
            session.execute_write(
                _write_batch,
                TRANSACTION_QUERY,
                batch,
            )
            node_batches += 1

    # Step 3: Verify all relationship endpoints exist.
    # No relationships are inserted if this validation fails.
    verify_relationship_endpoints(
        driver,
        database,
        relationship_records,
    )

    # Step 4: Insert directed relationships in batches.
    with driver.session(database=database) as session:
        for batch in iter_batches(relationship_records, batch_size):
            session.execute_write(
                _write_batch,
                RELATIONSHIP_QUERY,
                batch,
            )
            relationship_batches += 1

    return {
        "elapsed_seconds": round(perf_counter() - start, 3),
        "transaction_records": len(transaction_records),
        "relationship_records": len(relationship_records),
        "node_batches": node_batches,
        "relationship_batches": relationship_batches,
    }

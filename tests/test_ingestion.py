
"""Neo4j integration tests for ChainTrace ingestion."""

import os
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from neo4j import GraphDatabase

from src.ingestion.load_neo4j import (
    TRANSACTION_QUERY,
    RELATIONSHIP_QUERY,
    _write_batch as unittest_write_batch,
)


@pytest.mark.integration
def test_neo4j_batch_ingestion_idempotence():
    """Verify directed MERGE writes without persisting test data."""

    load_dotenv(dotenv_path=".env")

    uri = os.environ["NEO4J_URI"]
    username = os.environ["NEO4J_USERNAME"]
    password = os.environ["NEO4J_PASSWORD"]
    database = os.getenv("NEO4J_DATABASE", "neo4j")

    # Generate unique synthetic IDs for this test.
    first_id = -(uuid4().int % (2**62) + 1)
    second_id = -(uuid4().int % (2**62) + 1)

    transactions = [
        {
            "tx_id": first_id,
            "classification": "illicit",
            "time_step": 1,
            "features": [1.0] * 165,
        },
        {
            "tx_id": second_id,
            "classification": "licit",
            "time_step": 2,
            "features": [2.0] * 165,
        },
    ]

    relationships = [
        {
            "source_id": first_id,
            "target_id": second_id,
        }
    ]

    with GraphDatabase.driver(
        uri,
        auth=(username, password),
    ) as driver:

        driver.verify_connectivity()

        with driver.session(database=database) as session:
            tx = session.begin_transaction()

            try:
                # Perform the same writes twice.
                for _ in range(2):
                    tx.run(
                        TRANSACTION_QUERY,
                        rows=transactions,
                    ).consume()

                    tx.run(
                        RELATIONSHIP_QUERY,
                        rows=relationships,
                    ).consume()

                # Verify that only two synthetic nodes exist.
                result = tx.run(
                    """
                    MATCH (t:Transaction)
                    WHERE t.tx_id IN $ids
                    RETURN count(t) AS total
                    """,
                    ids=[first_id, second_id],
                )

                assert result.single()["total"] == 2

                # Verify exactly one directed relationship.
                result = tx.run(
                    """
                    MATCH (a:Transaction {tx_id: $source_id})
                        -[r:FLOW_TO]->
                        (b:Transaction {tx_id: $target_id})
                    RETURN count(r) AS total
                    """,
                    source_id=first_id,
                    target_id=second_id,
                )

                assert result.single()["total"] == 1

                # Verify stored feature ordering and classification.
                result = tx.run(
                    """
                    MATCH (t:Transaction {tx_id: $tx_id})
                    RETURN t.classification AS classification,
                        t.time_step AS time_step,
                        size(t.features) AS feature_count,
                        t.features[0] AS first_feature
                    """,
                    tx_id=first_id,
                )

                record = result.single()

                assert record["classification"] == "illicit"
                assert record["time_step"] == 1
                assert record["feature_count"] == 165
                assert record["first_feature"] == 1.0

            finally:
                # Never persist synthetic test transactions.
                tx.rollback()

from unittest.mock import MagicMock, call, patch

from src.ingestion.load_neo4j import (
    TRANSACTION_QUERY,
    RELATIONSHIP_QUERY,
    ingest_records,
)


def test_batch_ingestion_workflow():
    """Verify batching, ordering, and ingestion statistics."""

    driver = MagicMock()
    session = driver.session.return_value.__enter__.return_value

    transactions = [
        {
            "tx_id": i,
            "classification": "licit",
            "time_step": 1,
            "features": [float(i)] * 165,
        }
        for i in range(1, 6)
    ]

    relationships = [
        {"source_id": 1, "target_id": 2},
        {"source_id": 2, "target_id": 3},
        {"source_id": 3, "target_id": 4},
    ]

    with patch(
        "src.ingestion.load_neo4j.ensure_transaction_constraint"
    ) as constraint, patch(
        "src.ingestion.load_neo4j.verify_relationship_endpoints"
    ) as verify:

        result = ingest_records(
            driver,
            "neo4j",
            transactions,
            relationships,
            batch_size=2,
        )

    constraint.assert_called_once_with(driver, "neo4j")
    verify.assert_called_once_with(
        driver, "neo4j", relationships
    )

    assert result["transaction_records"] == 5
    assert result["relationship_records"] == 3
    assert result["node_batches"] == 3
    assert result["relationship_batches"] == 2
    assert result["elapsed_seconds"] >= 0

    expected_calls = [
        call(
            unittest_write_batch,
            TRANSACTION_QUERY,
            transactions[0:2],
        ),
        call(
            unittest_write_batch,
            TRANSACTION_QUERY,
            transactions[2:4],
        ),
        call(
            unittest_write_batch,
            TRANSACTION_QUERY,
            transactions[4:5],
        ),
        call(
            unittest_write_batch,
            RELATIONSHIP_QUERY,
            relationships[0:2],
        ),
        call(
            unittest_write_batch,
            RELATIONSHIP_QUERY,
            relationships[2:3],
        ),
    ]

    assert session.execute_write.call_args_list == expected_calls


def test_missing_endpoints_prevent_relationship_writes():
    """Verify an endpoint failure stops relationship ingestion."""

    driver = MagicMock()
    session = driver.session.return_value.__enter__.return_value

    transactions = [
        {
            "tx_id": 101,
            "classification": "licit",
            "time_step": 1,
            "features": [1.0] * 165,
        }
    ]

    relationships = [
        {"source_id": 101, "target_id": 999}
    ]

    with patch(
        "src.ingestion.load_neo4j.ensure_transaction_constraint"
    ), patch(
        "src.ingestion.load_neo4j.verify_relationship_endpoints",
        side_effect=ValueError("Missing endpoints"),
    ):
        with pytest.raises(ValueError, match="Missing endpoints"):
            ingest_records(
                driver,
                "neo4j",
                transactions,
                relationships,
                batch_size=2,
            )

    assert session.execute_write.call_count == 1


def test_invalid_ingestion_batch_size():
    """Reject invalid batch sizes before connecting to Neo4j."""

    driver = MagicMock()

    with pytest.raises(ValueError, match="Batch size"):
        ingest_records(driver, "neo4j", [], [], batch_size=0)

    driver.session.assert_not_called()


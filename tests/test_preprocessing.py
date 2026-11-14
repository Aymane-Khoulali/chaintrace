
"""Unit tests for ChainTrace preprocessing and validation."""

import numpy as np
import pandas as pd
import pytest

from src.ingestion.preprocess import (
    FEATURE_COUNT,
    normalize_classifications,
    select_time_step_subset,
    prepare_transaction_records,
    prepare_relationship_records,
    iter_batches,
)
from src.ingestion.validate import (
    DataValidationError,
    validate_relationships,
    validate_transactions,
)


@pytest.fixture
def sample_data():
    """Create three small, valid synthetic transaction records."""

    classes = pd.DataFrame({
        "txId": [101, 102, 103],
        "class": ["1", "2", "unknown"],
    })

    features = pd.DataFrame({
        "txId": [101, 102, 103],
        "time_step": [1, 2, 3],
        **{
            f"feature_{i}": [float(i), float(i + 1), float(i + 2)]
            for i in range(1, FEATURE_COUNT + 1)
        },
    })

    edges = pd.DataFrame({
        "txId1": [101, 102],
        "txId2": [102, 103],
    })

    return classes, features, edges


def test_classification_mapping(sample_data):
    classes, _, _ = sample_data

    normalized = normalize_classifications(classes)

    assert normalized["class"].tolist() == [
        "illicit", "licit", "unknown"
    ]

    # Original data must remain unchanged.
    assert classes["class"].tolist() == ["1", "2", "unknown"]


def test_valid_transactions(sample_data):
    classes, features, _ = sample_data

    normalized = normalize_classifications(classes)

    summary = validate_transactions(normalized, features)

    assert summary["status"] == "PASSED"
    assert summary["transactions"] == 3
    assert summary["numerical_features"] == 165


def test_duplicate_transaction_id_rejected(sample_data):
    classes, features, _ = sample_data

    classes.loc[1, "txId"] = 101
    normalized = normalize_classifications(classes)

    with pytest.raises(DataValidationError, match="Duplicate"):
        validate_transactions(normalized, features)


def test_invalid_classification_rejected(sample_data):
    classes, features, _ = sample_data

    classes.loc[0, "class"] = "invalid"
    normalized = normalize_classifications(classes)

    with pytest.raises(DataValidationError, match="Invalid"):
        validate_transactions(normalized, features)


def test_missing_feature_rejected(sample_data):
    classes, features, _ = sample_data

    features.loc[0, "feature_1"] = np.nan
    normalized = normalize_classifications(classes)

    with pytest.raises(DataValidationError, match="Missing"):
        validate_transactions(normalized, features)


def test_infinite_feature_rejected(sample_data):
    classes, features, _ = sample_data

    features.loc[0, "feature_1"] = np.inf
    normalized = normalize_classifications(classes)

    with pytest.raises(DataValidationError, match="Non-finite"):
        validate_transactions(normalized, features)


def test_valid_relationships(sample_data):
    _, _, edges = sample_data

    summary = validate_relationships(edges, {101, 102, 103})

    assert summary["status"] == "PASSED"
    assert summary["relationships"] == 2


def test_duplicate_edge_rejected(sample_data):
    _, _, edges = sample_data

    duplicate = pd.concat(
        [edges, edges.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(DataValidationError, match="Duplicate"):
        validate_relationships(duplicate, {101, 102, 103})


def test_self_loop_rejected(sample_data):
    _, _, edges = sample_data

    edges.loc[0, "txId2"] = 101

    with pytest.raises(DataValidationError, match="Self-loop"):
        validate_relationships(edges, {101, 102, 103})


def test_invalid_endpoint_rejected(sample_data):
    _, _, edges = sample_data

    edges.loc[0, "txId2"] = 999

    with pytest.raises(DataValidationError, match="endpoint"):
        validate_relationships(edges, {101, 102, 103})


def test_time_step_subset(sample_data):
    classes, features, edges = sample_data

    subset_classes, subset_features, subset_edges = (
        select_time_step_subset(
            classes, features, edges,
            start_step=1,
            end_step=2,
        )
    )

    assert set(subset_features["txId"]) == {101, 102}
    assert set(subset_classes["txId"]) == {101, 102}

    # 101 -> 102 is retained; 102 -> 103 is excluded.
    assert len(subset_edges) == 1
    assert subset_edges.iloc[0]["txId1"] == 101
    assert subset_edges.iloc[0]["txId2"] == 102

    # Original DataFrames remain unchanged.
    assert len(features) == 3
    assert len(edges) == 2


def test_invalid_time_step_range_rejected(sample_data):
    classes, features, edges = sample_data

    with pytest.raises(ValueError, match="Time-step range"):
        select_time_step_subset(
            classes, features, edges,
            start_step=10,
            end_step=1,
        )

def test_transaction_record_feature_order(sample_data):
    classes, features, _ = sample_data
    normalized = normalize_classifications(classes)

    records = prepare_transaction_records(normalized, features)

    assert len(records) == 3
    assert records[0]["tx_id"] == 101
    assert records[0]["classification"] == "illicit"
    assert records[0]["time_step"] == 1

    assert len(records[0]["features"]) == 165
    assert records[0]["features"][0] == 1.0
    assert records[0]["features"][164] == 165.0


def test_relationship_record_direction(sample_data):
    _, _, edges = sample_data

    records = prepare_relationship_records(
        edges, {101, 102, 103}
    )

    assert records == [
        {"source_id": 101, "target_id": 102},
        {"source_id": 102, "target_id": 103},
    ]


def test_batch_preparation():
    records = list(range(7))

    batches = list(iter_batches(records, batch_size=3))

    assert batches == [
        [0, 1, 2],
        [3, 4, 5],
        [6],
    ]

    with pytest.raises(ValueError):
        list(iter_batches(records, batch_size=0))


def test_transaction_records_with_reordered_columns(sample_data):
    """Column order must not change Neo4j transaction records."""
    classes, features, _ = sample_data
    normalized = normalize_classifications(classes)

    expected = prepare_transaction_records(normalized, features)

    reordered = features[
        ["feature_2", "txId", "time_step", "feature_1"]
        + [f"feature_{i}" for i in range(3, 166)]
    ]

    actual = prepare_transaction_records(normalized, reordered)

    assert actual == expected

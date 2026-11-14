
"""Preprocessing utilities for the Elliptic Bitcoin dataset."""

from pathlib import Path

import pandas as pd

FEATURE_COUNT = 165

FEATURE_COLUMNS = (
    ["txId", "time_step"]
    + [f"feature_{i}" for i in range(1, FEATURE_COUNT + 1)]
)

CLASS_MAPPING = {
    "1": "illicit",
    "2": "licit",
    "unknown": "unknown",
}


def load_elliptic_data(data_dir: str | Path) -> tuple[
    pd.DataFrame, pd.DataFrame, pd.DataFrame
]:
    """Read the three original Elliptic CSV files without modifying them."""

    data_dir = Path(data_dir)

    classes = pd.read_csv(
        data_dir / "elliptic_txs_classes.csv",
        dtype={"txId": "Int64", "class": "string"},
    )

    features = pd.read_csv(
        data_dir / "elliptic_txs_features.csv",
        header=None,
        names=FEATURE_COLUMNS,
        dtype={
            "txId": "Int64",
            "time_step": "Int64",
            **{
                f"feature_{i}": "float32"
                for i in range(1, FEATURE_COUNT + 1)
            },
        },
    )

    edges = pd.read_csv(
        data_dir / "elliptic_txs_edgelist.csv",
        dtype={"txId1": "Int64", "txId2": "Int64"},
    )

    return classes, features, edges


def normalize_classifications(classes: pd.DataFrame) -> pd.DataFrame:
    """Normalize Elliptic labels while preserving transaction IDs."""

    normalized = classes.copy()

    # Preserve invalid labels for the validation stage to reject.
    normalized["class"] = (
        normalized["class"]
        .astype("string")
        .str.strip()
        .map(CLASS_MAPPING)
    )

    return normalized

def select_time_step_subset(
    classes: pd.DataFrame,
    features: pd.DataFrame,
    edges: pd.DataFrame,
    start_step: int = 1,
    end_step: int = 10,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Select a temporal subset while preserving valid edge endpoints."""

    if not (
        isinstance(start_step, int)
        and not isinstance(start_step, bool)
        and isinstance(end_step, int)
        and not isinstance(end_step, bool)
        and 1 <= start_step <= end_step <= 49
    ):
        raise ValueError(
            "Time-step range must satisfy 1 <= start_step <= end_step <= 49."
        )

    # Select transactions within the requested time steps.
    subset_features = features.loc[
        features["time_step"].between(start_step, end_step)
    ].copy()

    selected_ids = set(subset_features["txId"].dropna())

    # Retain classifications for selected transactions only.
    subset_classes = classes.loc[
        classes["txId"].isin(selected_ids)
    ].copy()

    # An edge is retained only if BOTH endpoints are selected.
    subset_edges = edges.loc[
        edges["txId1"].isin(selected_ids)
        & edges["txId2"].isin(selected_ids)
    ].copy()

    return subset_classes, subset_features, subset_edges


def prepare_transaction_records(
    classes: pd.DataFrame,
    features: pd.DataFrame,
) -> list[dict]:
    """Prepare ordered, Neo4j-compatible transaction records."""

    from .validate import validate_transactions

    validate_transactions(classes, features)

    classification_lookup = classes.set_index("txId")["class"]
    feature_names = FEATURE_COLUMNS[2:]

    records = []

    ordered_features = features.loc[:, FEATURE_COLUMNS]
    for row in ordered_features.itertuples(index=False, name=None):
        tx_id = int(row[0])
        time_step = int(row[1])

        records.append({
            "tx_id": tx_id,
            "classification": str(classification_lookup.loc[tx_id]),
            "time_step": time_step,
            "features": [float(value) for value in row[2:]],
        })

    return records


def prepare_relationship_records(
    edges: pd.DataFrame,
    valid_transaction_ids: set,
) -> list[dict]:
    """Prepare directed FLOW_TO relationship records."""

    from .validate import validate_relationships

    validate_relationships(edges, valid_transaction_ids)

    return [
        {"source_id": int(source), "target_id": int(target)}
        for source, target in edges[
            ["txId1", "txId2"]
        ].itertuples(index=False, name=None)
    ]


def iter_batches(records, batch_size: int = 1000):
    """Yield consecutive batches without changing record order."""

    if not isinstance(batch_size, int) or isinstance(batch_size, bool):
        raise ValueError("Batch size must be a positive integer.")

    if batch_size <= 0:
        raise ValueError("Batch size must be a positive integer.")

    for start in range(0, len(records), batch_size):
        yield records[start:start + batch_size]

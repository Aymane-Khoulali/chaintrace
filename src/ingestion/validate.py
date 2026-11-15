
"""Validation utilities for the ChainTrace ingestion pipeline."""

import numpy as np
import pandas as pd

from .preprocess import FEATURE_COLUMNS, FEATURE_COUNT


class DataValidationError(ValueError):
    """Raised when Elliptic data fails validation."""


def validate_transactions(
    classes: pd.DataFrame,
    features: pd.DataFrame,
) -> dict:
    """Validate classification and feature records before ingestion."""

    errors = []

    # Required columns
    if not {"txId", "class"}.issubset(classes.columns):
        errors.append("Classification file has missing required columns.")

    if not set(FEATURE_COLUMNS).issubset(features.columns):
        errors.append("Features file has missing required columns.")

    if errors:
        raise DataValidationError("\n".join(errors))

    # Missing identifiers
    if classes["txId"].isna().any():
        errors.append("Missing transaction IDs in classifications.")

    if features["txId"].isna().any():
        errors.append("Missing transaction IDs in features.")

    # Duplicate identifiers
    if classes["txId"].duplicated().any():
        errors.append("Duplicate transaction IDs in classifications.")

    if features["txId"].duplicated().any():
        errors.append("Duplicate transaction IDs in features.")

    # Classification validity (after normalization)
    valid_classes = {"licit", "illicit", "unknown"}

    if not classes["class"].isin(valid_classes).all():
        errors.append("Invalid or missing classification values.")

    # Time steps
    if (
        features["time_step"].isna().any()
        or not features["time_step"].between(1, 49).all()
    ):
        errors.append("Missing or invalid time steps.")

    # Numerical features
    feature_names = FEATURE_COLUMNS[2:]

    if len(feature_names) != FEATURE_COUNT:
        errors.append("Incorrect numerical feature count.")

    if features[feature_names].isna().any().any():
        errors.append("Missing numerical feature values.")

    feature_values = features[feature_names].to_numpy(dtype=np.float64)

    if not np.isfinite(feature_values).all():
        errors.append("Non-finite numerical feature values.")

    # Cross-file identifiers
    class_ids = set(classes["txId"].dropna())
    feature_ids = set(features["txId"].dropna())

    if class_ids != feature_ids:
        errors.append("Classification and feature transaction IDs differ.")

    if errors:
        raise DataValidationError("\n".join(errors))

    return {
        "transactions": len(features),
        "unique_transaction_ids": len(feature_ids),
        "numerical_features": FEATURE_COUNT,
        "time_steps": int(features["time_step"].nunique()),
        "classification_counts": classes["class"].value_counts().to_dict(),
        "status": "PASSED",
    }


def validate_relationships(
    edges: pd.DataFrame,
    valid_transaction_ids: set,
) -> dict:
    """Validate edge-list integrity and directed relationships."""

    errors = []

    required_columns = {"txId1", "txId2"}

    if not required_columns.issubset(edges.columns):
        raise DataValidationError("Edge list has missing required columns.")

    if edges[["txId1", "txId2"]].isna().any().any():
        errors.append("Missing relationship endpoints.")

    if edges.duplicated(subset=["txId1", "txId2"]).any():
        errors.append("Duplicate directed relationships.")

    if (edges["txId1"] == edges["txId2"]).any():
        errors.append("Self-loop relationships detected.")

    endpoints = set(edges["txId1"].dropna()) | set(
        edges["txId2"].dropna()
    )

    invalid_endpoints = endpoints - valid_transaction_ids

    if invalid_endpoints:
        errors.append(
            f"{len(invalid_endpoints)} relationship endpoints "
            "do not reference valid transactions."
        )

    if errors:
        raise DataValidationError("\n".join(errors))

    return {
        "relationships": len(edges),
        "unique_endpoint_ids": len(endpoints),
        "invalid_endpoints": 0,
        "duplicate_edges": 0,
        "self_loops": 0,
        "status": "PASSED",
    }

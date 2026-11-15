"""Unit tests for the ChainTrace analytics export validator."""

import csv

import pytest

from scripts import validate_analytics_exports as validator


def write_export(path, rows, value_column):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["txId", "classification", value_column],
        )
        writer.writeheader()
        writer.writerows(rows)


def test_valid_community_export(tmp_path, monkeypatch):
    monkeypatch.setattr(validator, "EXPECTED_NODES", 2)
    monkeypatch.setattr(
        validator,
        "EXPECTED_CLASSES",
        {"licit": 1, "unknown": 1},
    )

    path = tmp_path / "leiden.csv"
    write_export(path, [
        {"txId": 1, "classification": "licit", "communityId": 7},
        {"txId": 2, "classification": "unknown", "communityId": 7},
    ], "communityId")

    assert validator.read_export(path, "communityId") == {
        1: 7,
        2: 7,
    }


def test_duplicate_transaction_rejected(tmp_path):
    path = tmp_path / "duplicate.csv"
    write_export(path, [
        {"txId": 1, "classification": "licit", "communityId": 7},
        {"txId": 1, "classification": "licit", "communityId": 8},
    ], "communityId")

    with pytest.raises(ValueError, match="Duplicate transaction"):
        validator.read_export(path, "communityId")


@pytest.mark.parametrize("invalid_score", ["-1", "nan", "inf"])
def test_invalid_betweenness_rejected(tmp_path, invalid_score):
    path = tmp_path / "betweenness.csv"
    write_export(path, [
        {
            "txId": 1,
            "classification": "licit",
            "betweenness": invalid_score,
        },
    ], "betweenness")

    with pytest.raises(ValueError, match="Invalid betweenness"):
        validator.read_export(path, "betweenness")


def test_incorrect_classification_counts_rejected(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(validator, "EXPECTED_NODES", 1)
    monkeypatch.setattr(
        validator,
        "EXPECTED_CLASSES",
        {"illicit": 1},
    )

    path = tmp_path / "classes.csv"
    write_export(path, [
        {"txId": 1, "classification": "licit", "communityId": 3},
    ], "communityId")

    with pytest.raises(ValueError, match="classification counts"):
        validator.read_export(path, "communityId")


def test_ari_identical_partitions_with_different_ids():
    first = {1: 10, 2: 10, 3: 20, 4: 20}
    second = {1: 99, 2: 99, 3: 77, 4: 77}

    assert validator.adjusted_rand_index(first, second) == pytest.approx(1.0)


def test_ari_different_partitions():
    first = {1: 10, 2: 10, 3: 20, 4: 20}
    second = {1: 30, 2: 40, 3: 30, 4: 40}

    assert validator.adjusted_rand_index(first, second) < 1.0


def test_ari_identical_single_community_different_labels():
    first = {1: 10, 2: 10, 3: 10, 4: 10}
    second = {1: 99, 2: 99, 3: 99, 4: 99}

    assert validator.adjusted_rand_index(
        first, second
    ) == pytest.approx(1.0)


def test_ari_identical_singletons_different_labels():
    first = {1: 10, 2: 20, 3: 30, 4: 40}
    second = {1: 91, 2: 92, 3: 93, 4: 94}

    assert validator.adjusted_rand_index(
        first, second
    ) == pytest.approx(1.0)

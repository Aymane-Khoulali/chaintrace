"""Validate ChainTrace GDS CSV exports and compare community partitions."""

import argparse
import csv
import math
from collections import Counter
from math import comb
from pathlib import Path

EXPECTED_NODES = 58_097
EXPECTED_CLASSES = {
    "licit": 11_944,
    "illicit": 524,
    "unknown": 45_629,
}


def read_export(path, value_column):
    assignments = {}
    classes = Counter()

    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, skipinitialspace=True)

        required = {"txId", "classification", value_column}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing required columns in {path}")

        for row in reader:
            tx_id = int(row["txId"])

            if tx_id in assignments:
                raise ValueError(f"Duplicate transaction ID: {tx_id}")

            classification = row["classification"].strip().strip('"')
            value = (
                float(row[value_column])
                if value_column == "betweenness"
                else int(row[value_column])
            )

            if value_column == "betweenness":
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"Invalid betweenness: {tx_id}")

            assignments[tx_id] = value
            classes[classification] += 1

    if len(assignments) != EXPECTED_NODES:
        raise ValueError(
            f"Expected {EXPECTED_NODES} transactions, "
            f"found {len(assignments)} in {path}"
        )

    if classes != EXPECTED_CLASSES:
        raise ValueError(
            f"Unexpected classification counts in {path}: {classes}"
        )

    return assignments


def adjusted_rand_index(first, second):
    first_sizes = Counter(first.values())
    second_sizes = Counter(second.values())
    joint = Counter(
        (first[tx_id], second[tx_id])
        for tx_id in first
    )

    def count_pairs(values):
        return sum(comb(n, 2) for n in values if n >= 2)

    n_pairs = comb(len(first), 2)
    shared = count_pairs(joint.values())
    first_pairs = count_pairs(first_sizes.values())
    second_pairs = count_pairs(second_sizes.values())

    expected = first_pairs * second_pairs / n_pairs
    maximum = (first_pairs + second_pairs) / 2
    denominator = maximum - expected

    if denominator == 0:
        same_partition = (
            first_pairs == second_pairs == shared
        )
        return 1.0 if same_partition else 0.0

    return (shared - expected) / denominator


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--leiden", required=True, type=Path)
    parser.add_argument("--louvain", required=True, type=Path)
    parser.add_argument("--betweenness", required=True, type=Path)
    args = parser.parse_args()

    leiden = read_export(args.leiden, "communityId")
    louvain = read_export(args.louvain, "communityId")
    betweenness = read_export(args.betweenness, "betweenness")

    if set(leiden) != set(louvain) or set(leiden) != set(betweenness):
        raise ValueError("Exports contain different transaction ID sets")

    leiden_sizes = Counter(leiden.values())
    louvain_sizes = Counter(louvain.values())
    scores = list(betweenness.values())

    print("=== CHAINTRACE ANALYTICS VALIDATION ===")
    print("Transactions:", len(leiden))
    print("Leiden communities:", len(leiden_sizes))
    print("Louvain communities:", len(louvain_sizes))
    print("Adjusted Rand Index:",
          f"{adjusted_rand_index(leiden, louvain):.6f}")
    print("Maximum betweenness:", max(scores))
    print("Positive betweenness:", sum(x > 0 for x in scores))
    print("Zero betweenness:", sum(x == 0 for x in scores))
    print("PASS: All three analytics exports validated.")


if __name__ == "__main__":
    main()

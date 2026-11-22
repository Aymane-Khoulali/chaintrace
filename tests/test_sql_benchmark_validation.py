"""Regression tests for SQL/Cypher benchmark validation."""

import csv

import pytest

from src.sql_comparison.benchmark import (
    canonical_hash,
    run_benchmark,
)


LICIT = [(42, "licit", 1)]
ILLICIT = [(42, "illicit", 1)]


class FakeSystems:
    def __init__(self, postgres_results, neo4j_results):
        self.postgres_results = iter(postgres_results)
        self.neo4j_results = iter(neo4j_results)

    def run_sql(self, name, params):
        result = next(self.postgres_results)
        if isinstance(result, Exception):
            raise result
        return result

    def run_cypher(self, name, params):
        result = next(self.neo4j_results)
        if isinstance(result, Exception):
            raise result
        return result, 1


@pytest.fixture
def cells():
    return [{
        "seed_group": "test",
        "tx_id": 42,
        "query": "Q01_lookup",
        "params": {"tx_id": 42},
        "k": "",
    }]


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_valid_results_record_hash_per_run(tmp_path, cells):
    systems = FakeSystems(
        postgres_results=[LICIT, LICIT],
        neo4j_results=[LICIT, LICIT],
    )
    path = tmp_path / "runs.csv"

    result = run_benchmark(
        systems, cells, warmup=0, repeats=2, raw_path=path
    )

    rows = read_rows(path)

    assert len(rows) == 4
    assert len(result) == 2
    assert all(r["results_identical"] for r in result)

    expected_count, expected_hash = canonical_hash(LICIT)

    assert all(
        r["result_sha256"] == expected_hash
        and int(r["rows"]) == expected_count
        for r in rows
    )


def test_detects_inconsistent_measured_runs(tmp_path, cells):
    systems = FakeSystems(
        postgres_results=[LICIT, ILLICIT],
        neo4j_results=[LICIT, LICIT],
    )
    path = tmp_path / "runs.csv"

    with pytest.raises(
        RuntimeError, match="Inconsistent results"
    ):
        run_benchmark(
            systems, cells, warmup=0, repeats=2, raw_path=path
        )

    pg_rows = [
        r for r in read_rows(path)
        if r["system"] == "postgres"
    ]

    assert len(pg_rows) == 2
    assert pg_rows[0]["result_sha256"] != pg_rows[1]["result_sha256"]


def test_rejects_sql_cypher_result_mismatch(tmp_path, cells):
    systems = FakeSystems(
        postgres_results=[LICIT],
        neo4j_results=[ILLICIT],
    )

    with pytest.raises(
        RuntimeError, match="SQL/Cypher result mismatch"
    ):
        run_benchmark(
            systems,
            cells,
            warmup=0,
            repeats=1,
            raw_path=tmp_path / "runs.csv",
        )


def test_rejects_database_query_failure(tmp_path, cells):
    systems = FakeSystems(
        postgres_results=[
            RuntimeError("Simulated database failure")
        ],
        neo4j_results=[LICIT],
    )

    with pytest.raises(
        RuntimeError, match="Benchmark query failed"
    ):
        run_benchmark(
            systems,
            cells,
            warmup=0,
            repeats=1,
            raw_path=tmp_path / "runs.csv",
        )


def test_warmups_are_not_recorded(tmp_path, cells):
    systems = FakeSystems(
        postgres_results=[ILLICIT, LICIT, LICIT],
        neo4j_results=[ILLICIT, LICIT, LICIT],
    )
    path = tmp_path / "runs.csv"

    run_benchmark(
        systems, cells, warmup=1, repeats=2, raw_path=path
    )

    rows = read_rows(path)
    expected_hash = canonical_hash(LICIT)[1]

    assert len(rows) == 4
    assert all(r["result_sha256"] == expected_hash for r in rows)

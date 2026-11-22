# ChainTrace — Independent Local Reproducibility Validation

**Date:** 2026-11-22
**Environment:** Apple Silicon macOS, Docker Desktop
**Dataset:** Elliptic Bitcoin Transaction Dataset, time steps 1–10
**Baseline:** main at commit 938eb77

## 1. PostgreSQL ingestion

PostgreSQL 16.16 was initialized using the project's Docker Compose
configuration.

The existing ChainTrace PostgreSQL loader reused the validated
preprocessing pipeline and imported the development subset.

| Metric | Result |
|---|---:|
| Transactions | 58,097 |
| Directed FLOW_TO-equivalent relationships | 71,732 |
| Illicit | 524 |
| Licit | 11,944 |
| Unknown | 45,629 |
| Transaction COPY | 7.813 s |
| Relationship COPY | 0.449 s |
| ANALYZE | 0.203 s |
| Total measured ingestion | 8.465 s |

All three loader count/classification verification checks passed.

Machine-specific ingestion evidence is preserved in
`postgres-ingestion-macos-20261122.json`.

## 2. Neo4j ingestion

The validated development-subset runner imported:

- 58,097 Transaction nodes
- 71,732 directed FLOW_TO relationships
- 59 transaction batches
- 72 relationship batches
- 13.024 seconds reported ingestion time

The pre-existing graph of 13 Facility nodes was preserved.

## 3. Cross-database equivalence

The project's `check_data_equivalence()` function reported:

| Check | Result |
|---|---|
| Full transaction ID, classification and time-step sets | Identical |
| Full directed relationship sets | Identical |
| Deterministic sample of 200 feature vectors | Identical within tolerance |
| Nodes on cycles of up to 6 hops | 0 |

The full feature-vector population was not compared exhaustively.

## 4. Corrected benchmark smoke test

Executed the integrated benchmark validation implementation against
both databases.

- 3 illicit transaction seeds
- Maximum traversal depth: 2
- 33 SQL/Cypher comparison cells
- 3 warm-up executions per system and cell
- 3 measured executions per system and cell
- 198 measured executions total
- 33/33 comparison cells passed
- All repeated measured results were consistent
- No SQL/Cypher result mismatches

This smoke test called `check_data_equivalence()` and
`run_benchmark()` directly. It did not execute the index experiment,
rewrite historical benchmark results, or run the complete benchmark.

The smoke-test raw CSV was written to a temporary directory and
removed afterward. Its successful terminal output is the available
execution evidence.

## 5. Limitations

- The local smoke test is not a full reproduction of Aya's original
  431-cell benchmark.
- Performance comparisons across different machines are not
  controlled comparisons.
- Neo4j's driver-reported timing metadata should not be interpreted
  as pure database-server execution time.
- The development dataset includes only Elliptic time steps 1–10.

## 6. Provenance

Aya's original benchmark evidence remains unchanged in
`benchmarks/results/` and `docs/benchmark-results.md`.

Local PostgreSQL ingestion evidence is stored separately to avoid
overwriting the original measurements.

# ChainTrace — Benchmark Methodology

**Owner:** Aya Cheqri
**Workstream:** Option C — SQL Comparison & Performance Evaluation
**Status:** Proposed — pending team review
**Related:** [sql-comparison-plan.md](sql-comparison-plan.md), requirements Q13–Q15, NFR-03
**Related issue:** #8

## 1. Research Questions

1. **Depth** — How does latency grow with the number of hops k (1…6) in
   Neo4j (`*1..k`) and PostgreSQL (`WITH RECURSIVE`, self-joins)?
2. **Size** — How does each system scale from the development subset to
   the full dataset?
3. **Query type** — Which system is faster for lookups, local traversals
   and global aggregates (fan-in / fan-out)?
4. **Design choices** — What is the measured effect of an index or a
   schema change (before/after experiments)?
5. **Ingestion** — How long does each system take to load the same data,
   and how much disk does it use?

## 2. Metrics

| Metric | How it is measured | Neo4j | PostgreSQL |
|---|---|---|---|
| Client latency (ms) — main metric | `time.perf_counter()` around execution + fetching all rows in Python | Neo4j Python driver | psycopg 3 |
| Server time (ms) | reported by the engine | `result_available_after` + `result_consumed_after` | `Execution Time` from `EXPLAIN ANALYZE` (separate run) |
| Work done | execution plan counters | `PROFILE`: db hits, rows per operator | `EXPLAIN (ANALYZE, BUFFERS)`: shared hit/read blocks |
| Rows + result hash | normalized result (sql-comparison-plan.md §6) | ✓ | ✓ |
| Ingestion time (s) | wall clock: nodes, relationships, indexes separately | ingestion pipeline timings | `COPY` and batched `INSERT` |
| Disk usage | after loading | size of the Neo4j data volume | `pg_total_relation_size`, `pg_database_size` |
| Memory / CPU | `docker stats` sampled every second during a run | container | container |

`EXPLAIN` / `PROFILE` are never run inside the timed loop (they add
overhead); plans are captured in a separate run.

## 3. Datasets and Parameters

### 3.1 Dataset sizes

| Name | Time steps | Transactions | Relationships | Status |
|---|---|---|---|---|
| S (development) | 1–10 | 58,097 | 71,732 | validated |
| M | 1–25 | to measure | to measure | proposal |
| L (full) | 1–49 | 203,769 | 234,355 | after team review of resources |

Subsets are cut by time step, like the ingestion pipeline, so S ⊂ M ⊂ L.
Both databases load the same preprocessed data.

### 3.2 Depths, seeds and thresholds

- k = 1, 2, 3, 4, 5, 6 for Q05 / Q06 and their Cypher equivalents.
- k = 2 and 3 for the self-join comparison.
- 20 seed transactions per dataset, fixed in `benchmarks/seeds.json`
  (random seed 42): 10 illicit (small, medium and large neighbourhoods),
  5 unknown, 5 highest-degree hubs. Same seeds in both systems.
- Fan-in / fan-out thresholds: 5, 10, 20 with `LIMIT 100`.
- Timeout of 60 s per query; a timeout is recorded, never ignored.

## 4. Controlled Environment

| Factor | Control |
|---|---|
| Hardware | same laptop for every run; CPU, RAM, OS and disk recorded; charger plugged in, other apps closed |
| Isolation | Neo4j and PostgreSQL in Docker with the same limits (proposal: 2 CPUs, 3 GB RAM each); only one database running during a measurement |
| Versions | pinned images (`neo4j:2026.10.1`, `postgres:16`), saved with the results |
| Memory | Neo4j: heap 1 GB, page cache 1 GB; PostgreSQL: `shared_buffers=1GB`, `work_mem=64MB`, `jit=off` |
| Indexes | baseline = approved design (Neo4j uniqueness constraint on `tx_id`; PostgreSQL primary keys + incoming index); one change at a time in experiments |
| Statistics | `ANALYZE` after each PostgreSQL load; wait for Neo4j indexes to be online |
| Order effects | queries run in shuffled order (fixed shuffle seed) |
| Code | git commit hash saved with each result |

### Cache states
- **Warm** (main results): 3 warm-up runs ignored, then 10 measured runs.
- **Cold**: restart the database container before each of 5 runs. The
  operating system cache is not cleared on Windows/macOS Docker; this is
  documented as a limitation.

Benchmarks use their own Docker volumes / schema so that dropping an index
never affects teammates' data. No `DROP DATABASE`, no global `DETACH DELETE`.

## 5. Profiling Plan

### Neo4j — EXPLAIN / PROFILE
- `EXPLAIN` checks the plan without running the query: a lookup must use
  `NodeUniqueIndexSeek`, not `NodeByLabelScan`.
- `PROFILE` on Q01–Q06 for k = 1, 3, 6: total db hits, rows per operator,
  type of expand operator.

### PostgreSQL — EXPLAIN (ANALYZE, BUFFERS)
- Saved as text and JSON.
- What we read: scan type (`Index Only Scan` vs `Seq Scan`), join method
  (`Nested Loop` vs `Hash Join`), estimated vs actual rows, buffers,
  planning vs execution time.
## 6. Controlled Experiments (before / after one change)

| ID | Change | Query | Expected effect | Evidence |
|---|---|---|---|---|
| **E1** (required) | PostgreSQL with vs without `idx_tx_flow_dst_src` | Q05 upstream (k = 1, 3, 6), Q07 fan-in | removing the index may change scan or join choices; record the actual plans and measured latency | latency table + both `EXPLAIN (ANALYZE, BUFFERS)` plans |
| **E2** | Neo4j with vs without the uniqueness constraint on `tx_id` (separate container) | Q01, seed lookup of Q06 | `NodeByLabelScan` instead of `NodeUniqueIndexSeek` | `PROFILE` before/after + latency |
| **E3** | PostgreSQL features inline vs separate `transaction_features` table | Q01, Q06 (k = 6), count by classification | smaller main table → fewer buffers read | table sizes + buffers + latency |
| **E4** (optional) | ingestion method: PostgreSQL `COPY` vs batched `INSERT … ON CONFLICT DO NOTHING` vs Neo4j batched `MERGE` | ingestion of S | separates the effect of the engine from the loading method | ingestion table |

E4 keeps the ingestion comparison fair: `COPY` is PostgreSQL's fastest
native method, while our Neo4j pipeline uses batched `MERGE` through the
driver. Comparing only those two would mix engine and method.

## 7. Benchmark Scripts and Result Format

Planned files (implementation stage):

```
sql_comparison/
  schema.sql, indexes.sql, queries/*.sql
benchmarks/
  seeds.json            fixed seed transactions
  run_benchmark.py      runs one campaign (system, dataset, cache state)
  plots.py              tables and charts (pandas, matplotlib)
  results/
    raw/*.csv
    plans/*.txt|json
    environment.json    versions, hardware, Docker limits, git commit
```

One CSV row per measured execution:

`run_id, timestamp, git_commit, system, dataset, cache_state, query_id,
seed_tx_id, k, run_no, client_ms, server_ms, rows, result_sha256, timed_out`

## 8. Analysis and Presentation

- **Per measurement cell:** median (main value), p95, min, interquartile
  range over 10 runs; then median over the seeds.
- **Comparison:** ratio `PostgreSQL median / Neo4j median`. Cells where
  the result hashes differ are excluded and reported as bugs.
- **Tables:**
  1. ingestion time and disk usage per system and dataset;
  2. latency per query and depth (warm);
  3. latency per query and depth (cold);
  4. before/after results of E1–E4.
- **Charts (matplotlib):**
  1. latency vs k (log scale), one line per technique: Cypher,
     `WITH RECURSIVE`, self-join;
  2. latency vs dataset size (S, M, L) for k = 3 and k = 6;
  3. box plots of the 10 runs for selected queries (variance);
  4. bar chart of E1 (with / without index) and E2;
  5. stacked bar of ingestion time (nodes / relationships / indexes).
- Every number in the report is explained with the execution plan behind
  it (operators, buffers / db hits).
  - The interpretation is balanced: for each query type we state where
  Neo4j performs better, where PostgreSQL performs better, and why,
  based on the execution plans, not only on timings.

## 9. Evidence to Collect

- `environment.json` and the Docker Compose configuration used.
- Load-equivalence checks (counts, labels, degrees) for both systems.
- Raw CSV files, tables and charts (PNG) in `docs/figures/` or
  `benchmarks/results/`.
- Neo4j `PROFILE` screenshots and PostgreSQL `EXPLAIN` outputs for each
  experiment.
- SQL vs Cypher result-hash report for every benchmarked query.
- Short demo recording once experiments run on real data.

## 10. Threats to Validity

- One laptop with Docker: results are relative, not absolute;
  virtualization on Windows/macOS adds I/O overhead.
- The dataset fits in memory, so warm results mostly measure CPU work.
- Sparse graph: k-hop neighbourhoods stay small, which favours
  index-based SQL traversals; results may not apply to dense graphs.
- Python drivers add their own overhead; server times are reported next
  to client times to separate it.
- Cold cache is approximate (OS cache not cleared).

## 11. Next Steps (after the ingestion pipeline is merged)

1. Add a PostgreSQL service to `docker-compose.yml` (credentials in `.env`)
   and `psycopg[binary]` to `requirements.txt`.
2. Load the same preprocessed data into PostgreSQL and run the
   load-equivalence checks.
3. Agree on the final benchmark queries and seeds with Aymane.
4. Run experiments E1–E4, collect evidence, build tables and charts.
## 12. Reproducibility

The final implementation will provide:
- step-by-step instructions to start Neo4j and PostgreSQL with Docker
  Compose and configure `.env`;
- scripts to load the same validated dataset into both databases;
- one command to run each benchmark campaign;
- fixed seeds, pinned versions and recorded configurations, so another
  person can rebuild the databases and repeat the measurements.
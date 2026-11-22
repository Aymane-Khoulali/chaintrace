# ChainTrace — SQL vs Neo4j Benchmark Results

**Owner:** Aya Cheqri
**Related issue:** #8
**Run:** `20261121T100450Z` (raw data in `benchmarks/results/`)
**Methodology:** [`benchmark-methodology.md`](benchmark-methodology.md) · **Queries:** [`sql-comparison-plan.md`](sql-comparison-plan.md)

## 1. Setup

| Item | Value |
|---|---|
| Machine | Windows 11 laptop, Docker Desktop (WSL 2) |
| PostgreSQL | 16.16 (`postgres:16`), `shared_buffers=1GB`, `work_mem=64MB`, `jit=off`, 2 CPUs / 3 GB |
| Neo4j | 2026.10.1 Community (`neo4j:2026.10.1`), default memory settings |
| Client | Python 3.12.10, psycopg 3.3, neo4j driver 6.4; one long-lived connection / session per system |
| Data | Elliptic time steps 1–10: 58,097 transactions, 71,732 relationships |
| Protocol | warm cache, 3 warm-up runs discarded, 10 measured runs per cell, median per cell, then median over seeds |
| Seeds | 10 random illicit (seed 42), 5 highest-degree hubs, 5 deepest downstream, 5 deepest upstream (`benchmarks/seeds.json`) |
| Depths | k = 1…6 |

Both containers were running during the measurements; queries alternated between the two
systems cell by cell.

## 2. Equivalence checks (before any timing)

| Check | Result |
|---|---|
| Same transactions (id, label, time step) | ✅ 58,097 = 58,097, identical sets |
| Same relationships (direction preserved) | ✅ 71,732 = 71,732, identical sets |
| Same 165 features (random sample of 200) | ✅ identical |
| Cycles of length ≤ 6 | 0 — the subset is a DAG |
| SQL and Cypher results identical (SHA-256) | ✅ **431 / 431 cells** |

Because the subset is acyclic, SQL walks, Cypher relationship-unique paths and node-simple
paths all give the same reachable sets and minimum depths.

## 3. Results

Times are medians in milliseconds. *Client* = measured in Python, including network transfer
and result decoding. *Neo4j server* = `result_available_after + result_consumed_after`
reported by Neo4j (1 ms resolution).

### 3.1 Multi-hop tracing on the deepest seeds

![Downstream tracing vs depth](figures/bench_q06_downstream_vs_k.png)

**Q06 — downstream (5 deepest seeds)**

| k | rows | PostgreSQL | Neo4j client | Neo4j server |
|---:|---:|---:|---:|---:|
| 1 | 14 | 0.78 | 3.20 | 1.0 |
| 2 | 92 | 1.16 | 10.00 | 1.5 |
| 3 | 207 | 1.80 | 9.53 | 1.0 |
| 4 | 222 | 2.22 | 18.71 | 2.0 |
| 5 | 223 | 2.48 | 17.44 | 2.0 |
| 6 | 223 | 3.17 | 14.38 | 2.0 |

![Upstream tracing vs depth](figures/bench_q05_upstream_vs_k.png)

**Q05 — upstream (5 deepest seeds)**

| k | rows | PostgreSQL | Neo4j client | Neo4j server |
|---:|---:|---:|---:|---:|
| 1 | 182 | 1.08 | 10.20 | 1.0 |
| 2 | 335 | 1.70 | 15.25 | 2.0 |
| 3 | 503 | 2.35 | 20.02 | 2.0 |
| 4 | 635 | 2.29 | 24.82 | 2.0 |
| 5 | 707 | 2.80 | 26.85 | 2.0 |
| 6 | 759 | 3.02 | 26.70 | 2.0 |

On the 25 seeds overall (mostly small neighbourhoods, 1–2 rows), PostgreSQL stays around
0.8–1.0 ms and Neo4j around 3–4 ms for every k.

### 3.2 Lookups, 1-hop and fixed-depth self-joins (all 25 seeds)

![Fixed queries](figures/bench_fixed_queries.png)

| Query | PostgreSQL | Neo4j client | Neo4j server | Neo4j client − server |
|---|---:|---:|---:|---:|
| Q01 lookup | 0.77 | 2.75 | 1.0 | 1.75 |
| Q02 incoming | 0.80 | 3.55 | 1.0 | 2.55 |
| Q03 outgoing | 0.76 | 3.00 | 1.0 | 2.00 |
| 2-hop self-join | 0.82 | 3.39 | 1.0 | 2.39 |
| 3-hop self-join | 0.85 | 3.08 | 1.0 | 2.08 |

### 3.3 Global fan-in / fan-out (LIMIT 100)

![Fan-in / fan-out](figures/bench_fan_in_out.png)

| Query | PostgreSQL | Neo4j client | Neo4j server |
|---|---:|---:|---:|
| fan-in ≥ 5 | 29.58 | 34.03 | 26.0 |
| fan-in ≥ 10 | 22.47 | 32.64 | 25.5 |
| fan-in ≥ 20 | 20.16 | 28.92 | 23.5 |
| fan-out ≥ 5 | 20.84 | 37.70 | 29.0 |
| fan-out ≥ 10 | 21.23 | 31.26 | 24.5 |
| fan-out ≥ 20 | 20.84 | 28.74 | 25.0 |

### 3.4 Experiment E1 — effect of the incoming-flow index (PostgreSQL)

![E1](figures/bench_e1_index.png)

Upstream tracing (Q05) on 5 illicit seeds, with and without `idx_tx_flow_dst_src`:

| k | with index (ms) | without index (ms) | slowdown | shared buffers with → without | plan |
|---:|---:|---:|---:|---:|---|
| 1 | 0.70 | 8.81 | 12.5× | 20 → 1,946 | Index Only Scan → Seq Scan |
| 3 | 0.74 | 9.53 | 12.9× | 56 → 4,268 | Index Only Scan → Seq Scan |
| 6 | 0.74 | 9.71 | 13.1× | 56 → 4,268 | Index Only Scan → Seq Scan |

### 3.5 Ingestion (same machine)

![Ingestion](figures/bench_ingestion.png)

| System | Method | Time |
|---|---|---:|
| PostgreSQL | `COPY`, PK/FK/CHECK + index present | 22.1 s / 26.2 s (two runs) |
| Neo4j | batched `MERGE` through the Python driver (pipeline from PR #12) | 48.2 s |

Disk: `transactions` 97 MB and `tx_flow` 9 MB in PostgreSQL.

## 4. Interpretation

**1. End to end, PostgreSQL is faster on this workload.** For every query family, the
latency seen by the Python client is lower for PostgreSQL: about 0.8 ms versus about 3 ms
for small queries, and 1–3 ms versus 10–27 ms for deep traversals returning hundreds of rows.

**2. Most of the Neo4j time is spent outside the graph engine.** The Neo4j server reports
only 1–2 ms for every traversal, including k = 6 upstream from the deepest seeds (759 rows).
The rest of the client time (≈ 2 ms fixed per query, growing with the number of rows) is
Bolt transfer and record decoding in the Python driver, plus Docker networking on Windows.
The engine itself is therefore competitive with PostgreSQL; the client stack is what makes
the end-to-end difference.

**3. Depth affects the two systems differently.** PostgreSQL time grows steadily with k
(0.8 → 3.2 ms downstream, 1.1 → 3.0 ms upstream), because each recursion level performs
new index lookups on `tx_flow`. Neo4j server time stays almost flat (1 → 2 ms) because
relationships are followed directly from each node (index-free adjacency). This is the
behaviour expected from the two storage models; with a graph this sparse (≈ 1.2 relationships
per transaction, at most 1,046 transactions reached in 6 hops) the difference stays within a
few milliseconds.

**4. Global aggregations are close.** Fan-in and fan-out scan the whole edge set in both
systems. PostgreSQL (20–30 ms) and the Neo4j server (23–29 ms) are similar; PostgreSQL wins
end to end because it returns the 100 rows faster.

**5. Indexes matter for relational traversal.** Without the incoming-flow index, each
recursion level of upstream tracing becomes a sequential scan of `tx_flow`: 12–13× slower
and 76× more buffer reads at k = 3–6. In Neo4j, relationships can be followed in both
directions without any extra index; in PostgreSQL every traversal direction needs its own
index.

**6. Readability.** The Cypher queries express "everything within k hops" with a single
pattern (`*1..k`), while SQL needs a recursive CTE, or one extra join per hop for
fixed-depth queries. The SQL versions also needed explicit conditions to reproduce Cypher's
path rules (`f2.dst_tx_id <> f1.src_tx_id`, …).

**7. Ingestion.** `COPY` loaded the subset about twice as fast as the batched `MERGE`
pipeline. This compares loading methods as much as engines: `MERGE` checks for existing
nodes and relationships to make reruns idempotent, while `COPY` relies on constraints.

**Conclusion.** For this dataset size and these bounded investigation queries, a
well-indexed PostgreSQL schema gives lower end-to-end latency than Neo4j accessed from
Python, while the Neo4j engine itself answers traversals in 1–2 ms regardless of depth and
offers far simpler queries. Neo4j's advantage would be expected to grow with denser graphs,
deeper or unbounded traversals and path-oriented questions; PostgreSQL remains strong for
lookups, set-based aggregation and bulk loading.

## 5. Limitations

- One Windows laptop with Docker Desktop; results are relative, not absolute.
- Both containers ran at the same time; Neo4j used its default memory settings (no fixed
  heap / page cache), PostgreSQL used the benchmark configuration.
- Neo4j server time has a 1 ms resolution, so differences below 1 ms cannot be measured.
- Client time includes Python driver costs, which are higher for the Neo4j driver.
- Only the development subset (time steps 1–10) was measured; the subset is sparse and
  acyclic, which favours index-based SQL traversal.
- 5 seeds per "deep" group; results for other seeds may differ.
- Warm-cache results only; cold-cache runs were not performed.
- Ingestion compares two different loading methods (`COPY` vs `MERGE`).

## 6. Reproduce

```powershell
docker compose up -d postgres neo4j
python -m src.ingestion.run_ingestion                 # Neo4j, time steps 1-10
python -m src.sql_comparison.load_postgres --replace  # PostgreSQL, same data
python -m src.sql_comparison.benchmark --max-k 6
python -m src.sql_comparison.plot_benchmark --neo4j-load 48.189
```

Outputs: `benchmarks/seeds.json`, `benchmarks/results/benchmark_<run>.json`,
`benchmarks/results/raw/runs_<run>.csv`, `benchmarks/results/plans/`,
`docs/figures/bench_*.png`.

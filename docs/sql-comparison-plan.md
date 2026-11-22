# ChainTrace — SQL Comparison Plan

**Owner:** Aya Cheqri
**Workstream:** Option C — SQL Comparison & Performance Evaluation
**Status:** Proposed — pending team review
**Related issue:** #8

## 1. Objective

This document proposes a PostgreSQL model equivalent to the approved
Neo4j graph, the SQL versions of the investigation queries (Q01–Q08,
requirements.md), and how we will verify that SQL and Cypher return
the same results before comparing performance (FR-11, Q14).

## 2. Relational Model (PostgreSQL)

| Neo4j | PostgreSQL |
| --- | --- |
| `:Transaction` node | row in `transactions` |
| `tx_id` uniqueness constraint | `PRIMARY KEY (tx_id)` |
| `:FLOW_TO` relationship | row in `tx_flow` (`src_tx_id` → `dst_tx_id`) |
| relationship endpoints must exist | two `FOREIGN KEY`s |
| no duplicate relationship (MERGE) | `PRIMARY KEY (src_tx_id, dst_tx_id)` |

```sql
CREATE TABLE transactions (
    tx_id          BIGINT PRIMARY KEY,
    classification TEXT NOT NULL
                   CHECK (classification IN ('illicit','licit','unknown')),
    time_step      SMALLINT NOT NULL CHECK (time_step BETWEEN 1 AND 49),
    features       DOUBLE PRECISION[] NOT NULL
                   CHECK (cardinality(features) = 165)
);

CREATE TABLE tx_flow (
    src_tx_id BIGINT NOT NULL REFERENCES transactions (tx_id),
    dst_tx_id BIGINT NOT NULL REFERENCES transactions (tx_id),
    PRIMARY KEY (src_tx_id, dst_tx_id),
    CHECK (src_tx_id <> dst_tx_id)
);

-- incoming flows (Q02, Q05, fan-in Q07)
CREATE INDEX idx_tx_flow_dst_src ON tx_flow (dst_tx_id, src_tx_id);
```

Design decisions:

- Original Elliptic `txId` kept as `tx_id` (no surrogate key), so results
  can be compared id by id with Neo4j.
- Same normalized labels as Neo4j; `CHECK` rejects any other value.
- Edge direction preserved: `src_tx_id` = `txId1`, `dst_tx_id` = `txId2`.
- The primary key of `tx_flow` starts with `src_tx_id`, so it already
  serves outgoing traversals (Q03, Q06). A second index on
  `(dst_tx_id, src_tx_id)` serves incoming traversals.

## 3. Feature Storage Decision

Neo4j stores the 165 features as one ordered list property (`features`).
For a fair comparison, PostgreSQL stores the same data in the same order,
in one `DOUBLE PRECISION[]` column (position 1 in SQL = `feature_1`,
PostgreSQL arrays start at 1).

| Option | Decision |
| --- | --- |
| Array column | **Chosen** — equivalent to the Neo4j list property, order preserved |
| 165 columns `f1…f165` | Rejected — heavy schema, no query filters on a single feature |
| EAV table `(tx_id, feature_idx, value)` | Rejected — 203,769 × 165 ≈ 33.6 M rows |
| Drop the features | Rejected — PostgreSQL would look smaller and faster unfairly |
| Separate 1-to-1 table `transaction_features` | Kept as an **experiment**: traversals never read features, so moving them out shrinks the main table |

## 4. Relational vs Graph Model

| Aspect | PostgreSQL | Neo4j |
| --- | --- | --- |
| 1-hop neighbours | B-tree index lookup on `tx_flow` | follows relationships stored on the node (index-free adjacency) |
| k-hop tracing | `WITH RECURSIVE` or one self-join per hop | variable-length pattern `*1..k` |
| Query readability | SQL grows with depth | short, close to the question |
| Global aggregates (fan-in/fan-out) | very efficient (GROUP BY, hash aggregates) | must visit nodes; degrees are cheap to read |
| Integrity | PK, FK, CHECK enforced | uniqueness constraint (existence constraints are Enterprise-only) |
| Bulk loading | `COPY`, very fast | batched `MERGE` through the driver |

Hypotheses to test (not conclusions): PostgreSQL should be competitive
for lookups, shallow traversals and aggregates; Neo4j should degrade more
slowly as depth increases, and gives simpler queries for path questions.

## 5. SQL Equivalents of the Neo4j Queries

Query IDs follow `requirements.md`. Parameters are written `:tx_id`, `:k`,
`:min_degree`, `:limit` (in Python, psycopg uses `%(tx_id)s`).
Cypher versions are indicative; the final Cypher comes from Aymane
(Q01–Q06) and Mohamed (Q07–Q09).

### Q01 — Find transaction by ID

```sql
SELECT tx_id, classification, time_step
FROM transactions
WHERE tx_id = :tx_id;
```

Cypher: `MATCH (t:Transaction {tx_id: $tx_id}) RETURN t.tx_id, t.classification, t.time_step`

### Q02 — Incoming transactions (1 hop)

```sql
SELECT s.tx_id, s.classification
FROM tx_flow f
JOIN transactions s ON s.tx_id = f.src_tx_id
WHERE f.dst_tx_id = :tx_id
ORDER BY s.tx_id;
```

Cypher: `MATCH (s:Transaction)-[:FLOW_TO]->(:Transaction {tx_id: $tx_id}) RETURN s.tx_id, s.classification ORDER BY s.tx_id`

### Q03 — Outgoing transactions (1 hop)

Same query with `f.src_tx_id = :tx_id` and a join on `f.dst_tx_id`.
Cypher: `MATCH (:Transaction {tx_id: $tx_id})-[:FLOW_TO]->(d:Transaction) RETURN d.tx_id, d.classification ORDER BY d.tx_id`

### Q06 — Downstream tracing within k hops (`WITH RECURSIVE`)

```sql
WITH RECURSIVE reach (tx_id, depth) AS (
    SELECT f.dst_tx_id, 1
    FROM tx_flow f
    WHERE f.src_tx_id = :tx_id                     -- anchor: 1st hop
  UNION
    SELECT f.dst_tx_id, r.depth + 1
    FROM reach r
    JOIN tx_flow f ON f.src_tx_id = r.tx_id        -- expand one hop
    WHERE r.depth < :k                             -- depth bound
)
SELECT r.tx_id, t.classification, MIN(r.depth) AS depth
FROM reach r
JOIN transactions t ON t.tx_id = r.tx_id
WHERE r.tx_id <> :tx_id
GROUP BY r.tx_id, t.classification
ORDER BY r.tx_id;
```

Cypher:

```cypher
MATCH p = (s:Transaction {tx_id: $tx_id})-[:FLOW_TO*1..k]->(t:Transaction)
WHERE t <> s
RETURN t.tx_id, t.classification, min(length(p)) AS depth ORDER BY t.tx_id
```

- `UNION` (not `UNION ALL`) removes duplicate `(tx_id, depth)` rows at each
  level: when two paths reach the same transaction, the work is not doubled.
- `MIN(depth)` keeps the shortest distance, like `min(length(p))` in Cypher.
- The depth bound guarantees the query stops, even if a cycle existed.
- In Cypher, `k` cannot be a parameter inside `*1..k`: the Python code will
  insert a validated integer (1–10). In SQL, `:k` is a normal parameter.

### Q05 — Upstream tracing within k hops

Same as Q06 with the direction reversed (`f.dst_tx_id = r.tx_id`, returning
`f.src_tx_id`). Uses `idx_tx_flow_dst_src`; without it every level becomes
a full scan of `tx_flow` (index experiment, see benchmark-methodology.md).

### Q04 — Transactions within k hops of an illicit transaction (both directions)

```sql
WITH RECURSIVE reach (tx_id, depth) AS (
    SELECT n.nb, 1
    FROM (SELECT dst_tx_id AS nb FROM tx_flow WHERE src_tx_id = :tx_id
          UNION ALL
          SELECT src_tx_id FROM tx_flow WHERE dst_tx_id = :tx_id) n
  UNION
    SELECT n.nb, r.depth + 1
    FROM reach r
    CROSS JOIN LATERAL (
        SELECT f.dst_tx_id AS nb FROM tx_flow f WHERE f.src_tx_id = r.tx_id
        UNION ALL
        SELECT f.src_tx_id FROM tx_flow f WHERE f.dst_tx_id = r.tx_id
    ) n
    WHERE r.depth < :k
)
SELECT r.tx_id, t.classification, MIN(r.depth) AS depth
FROM reach r JOIN transactions t ON t.tx_id = r.tx_id
WHERE r.tx_id <> :tx_id
GROUP BY r.tx_id, t.classification
ORDER BY r.tx_id;
```

Cypher: `MATCH p = (s:Transaction {tx_id: $tx_id})-[:FLOW_TO*1..k]-(t) WHERE t <> s RETURN t.tx_id, t.classification, min(length(p)) AS depth`
`LATERAL` follows both directions while referencing the recursive CTE only
once (a PostgreSQL rule). The seed is chosen among `classification = 'illicit'`.

### Fixed-depth self-joins (comparison required by the project brief)

```sql
-- exactly 3 hops downstream
SELECT DISTINCT f3.dst_tx_id AS tx_id
FROM tx_flow f1
JOIN tx_flow f2 ON f2.src_tx_id = f1.dst_tx_id
JOIN tx_flow f3 ON f3.src_tx_id = f2.dst_tx_id
WHERE f1.src_tx_id = :tx_id
  AND f1.dst_tx_id <> :tx_id
  AND f2.dst_tx_id NOT IN (:tx_id, f1.dst_tx_id)
  AND f3.dst_tx_id NOT IN (:tx_id, f1.dst_tx_id, f2.dst_tx_id)
ORDER BY tx_id;
```

Cypher (node-simple paths):

```cypher
MATCH p = (s:Transaction {tx_id: $tx_id})-[:FLOW_TO*3]->(t)
WHERE all(n IN nodes(p)
          WHERE single(m IN nodes(p) WHERE m = n))
RETURN DISTINCT t.tx_id AS tx_id
ORDER BY tx_id
```

- One `JOIN` per hop: depth must be known when writing the SQL, while
  Cypher only changes one number.
- Self-joins return transactions at **exactly** k hops; `WITH RECURSIVE`
  returns **up to** k hops. Each is compared with the matching Cypher form.
- 2-hop and 3-hop versions will be benchmarked.

### Q07 / Q08 — High fan-in / fan-out transactions

```sql
-- Q07 fan-in (Q08: group by src_tx_id instead)
SELECT f.dst_tx_id AS tx_id, t.classification, COUNT(*) AS in_degree
FROM tx_flow f
JOIN transactions t ON t.tx_id = f.dst_tx_id
GROUP BY f.dst_tx_id, t.classification
HAVING COUNT(*) >= :min_degree
ORDER BY in_degree DESC, tx_id
LIMIT :limit;
```

Cypher: `MATCH (t:Transaction) WITH t, COUNT { ()-[:FLOW_TO]->(t) } AS in_degree WHERE in_degree >= $min_degree RETURN t.tx_id, t.classification, in_degree ORDER BY in_degree DESC, t.tx_id LIMIT $limit`

### Not reproduced in SQL

Q09 (chains), Q10–Q12 (centrality, communities) are graph-analytics tasks
(Mohamed's workstream) and are out of the SQL comparison scope, except
possibly a simple chain query if time allows.

## 6. Ensuring Equivalent Results

A performance comparison is only valid if both systems answer the same
question with the same rows.

### 6.1 Same input data

- Both databases are loaded from the same preprocessed output of the
  ingestion pipeline (same subset, same labels, same feature order).
- After loading, we compare in both systems: number of transactions,
  number of relationships, count per classification, count per time step,
  and in/out-degree distributions. Any difference blocks the benchmark.

### 6.2 Same results

- Every query has an explicit `ORDER BY` on both sides (Neo4j has no
  implicit order).
- Results are normalized (ids and depths as integers, labels as text,
  sorted by `tx_id`), then we store the row count and a SHA-256 hash of
  the result for each (query, seed, k, dataset).
- SQL and Cypher must produce the same hash before any timing is reported.

### 6.3 Validation steps

1. **Small hand-built graph** (about 18 transactions) containing a fan-out,
   a fan-in, a chain, a diamond (two paths to the same node) and an isolated
   node, with expected answers written by hand.
2. **Random synthetic graph** (about 2,000 transactions), compared with an
   independent BFS computed in Python (networkx).
3. **Real development subset** (time steps 1–10): SQL vs Cypher hash
   comparison for every benchmarked query, seed and depth.

### 6.4 Known semantic differences

| Difference | Handling |
| --- | --- |
| Reachability Q04–Q06 | Compare distinct reachable transactions and minimum hop distances, excluding the seed. Cyclic walks must not create extra output rows. |
| Exact-hop investigative tracing | Use node-simple paths in both databases: no transaction node may repeat within a path. PostgreSQL self-joins enforce pairwise node uniqueness; Cypher checks `nodes(p)`. |
| Traversal execution | Cypher variable-length patterns and SQL recursive CTEs can enumerate different intermediate paths. Compare equivalent outputs before interpreting timing differences. |
| Cypher `*1..k` enumerates paths; SQL `UNION` deduplicates per level | Same answer, different cost — reported as a finding |
| Result ordering | Explicit `ORDER BY` on both sides |

## 7. Points to Agree with Aymane

1. Final Cypher text for Q01–Q06 (Aymane) and Q07–Q08 (Mohamed); I only
   write the SQL equivalents, to avoid duplicating the tracing module.
2. Queries to benchmark — proposal: Q01, Q02, Q03, Q05, Q06 (k = 1…6),
   2/3-hop self-joins, Q07, Q08.
3. Seeds — a fixed list of transactions (random seed 42), mostly illicit,
   with small, medium and large neighbourhoods, plus high-degree hubs.
   Same seeds in both systems.
4. Direction for Q04: downstream, upstream or both.
5. Maximum depth: proposal k = 6.
6. PostgreSQL service added to `docker-compose.yml`, with credentials in `.env`.
7. With Mohamed: representative graph-analysis workloads (fan-in/fan-out
   thresholds, chain depth) so that Q07–Q09 benchmarks use realistic parameters.

## 8. Limitations

- The comparison runs on one laptop with Docker; results are relative,
  not absolute.
- The graph is sparse (about 1.15 relationships per transaction), so k-hop
  neighbourhoods stay small; this may favour index-based SQL traversals.
- The development subset is not representative of the full classification
  distribution (dataset-exploration.md, §8).
- Each system is tested with its natural, idiomatic query; a different
  formulation could change the results.
- Network structure does not prove illicit activity (NFR-06); this
  workstream measures database behaviour, not guilt.

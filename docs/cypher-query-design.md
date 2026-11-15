# ChainTrace — Cypher Query Design

**Workstream:** Option B — Graph Investigation & Analytics  
**Owner:** Mohamed Raiss  
**Status:** Query design with completed synthetic validation; full-dataset execution is pending  
**Branch target:** `docs/graph-investigation-planning`

## 1. Graph contract and assumptions

The assignment specifies this model:

```text
(:Transaction {tx_id, classification, time_step, features})
    -[:FLOW_TO]->
(:Transaction)
```

All queries below assume:

1. `tx_id` uniquely identifies one transaction.
2. `FLOW_TO` is directed from the upstream/source transaction to the downstream/target transaction.
3. Fan-in/fan-out counts represent distinct neighbouring transactions, not amounts.
4. The confirmed dataset mapping is `1 -> illicit`, `2 -> licit`, and `unknown -> unknown`. The normalized strings are stored in the `classification` property.

If the approved schema defines `FLOW_TO` in the opposite direction, reverse the in/out interpretation consistently. Do not silently flip it in individual queries.

## 2. Recommended parameters

| Parameter | Meaning | Initial synthetic-test value | Production policy |
|---|---|---:|---|
| `minInDegree` | Minimum distinct incoming neighbours | `3` | Select from observed degree percentiles; review p95/p99. |
| `minOutDegree` | Minimum distinct outgoing neighbours | `3` | Select from observed degree percentiles; review p95/p99. |
| `startTxId` | Anchor transaction ID | `-900008` in the executed test | Required for bounded chain investigation. |
| `endTxId` | Optional endpoint transaction ID | Not used in the recorded start-anchored chain result | Prefer an endpoint when known to constrain the search. |
| `maxDepth` | Maximum path length in relationships | `3` | Begin at 3; allow only values 1–6 for the template below. |
| `limit` | Maximum returned rows/paths | `20` | Keep result pages bounded and configurable. |
| `samplingSize` | Number of source nodes for approximate betweenness | `null` on tiny test | Set after memory/runtime testing; record it in results. |
| `samplingSeed` | Reproducible sampling seed | `42` | Keep fixed when comparing runs. |

The upper bound in a Cypher variable-length relationship pattern is query syntax, not an ordinary value filter. The sample chain query therefore uses a hard ceiling of six (`*1..6`) and additionally filters on `$maxDepth`. Validate `$maxDepth` as an integer in the range 1–6 in Python. Do not concatenate unvalidated text into Cypher.

## 3. Setup: uniqueness constraint and optional indexes

Run once against the target database (confirm the team's Neo4j version supports this syntax):

```cypher
CREATE CONSTRAINT transaction_tx_id IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

Optional indexes — add only if the final query workload uses these filters and `PROFILE` shows a benefit:

```cypher
CREATE INDEX transaction_classification_time_step IF NOT EXISTS
FOR (t:Transaction)
ON (t.classification, t.time_step);

CREATE INDEX transaction_time_step IF NOT EXISTS
FOR (t:Transaction)
ON (t.time_step);
```

The uniqueness constraint provides the main index needed for anchor lookups by `tx_id`. The feature vector is not used by these queries and should not be indexed for this workstream.

## 4. Fan-in query

**Question:** Which transactions have at least `$minInDegree` distinct incoming neighbours?

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
WHERE inDegree >= $minInDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    t.time_step AS timeStep,
    inDegree
ORDER BY inDegree DESC, txId ASC
LIMIT $limit;
```

**Expected output:** one row per qualifying transaction with its incoming-neighbour count and selected node properties.

**Interpretation:** high in-degree is a convergence/aggregation pattern. Review predecessor labels and their time steps, but do not label a transaction illicit based on degree alone.

## 5. Fan-out query

**Question:** Which transactions have at least `$minOutDegree` distinct outgoing neighbours?

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, count(DISTINCT target) AS outDegree
WHERE outDegree >= $minOutDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    t.time_step AS timeStep,
    outDegree
ORDER BY outDegree DESC, txId ASC
LIMIT $limit;
```

**Expected output:** one row per qualifying transaction with its outgoing-neighbour count.

**Interpretation:** high out-degree is a branching/distribution pattern. It may be consistent with legitimate batching or service activity; follow up with bounded chain/context inspection.

## 6. Combined in-degree/out-degree summary

**Question:** Which nodes are high-degree in either direction?

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, inDegree, count(DISTINCT target) AS outDegree
WHERE inDegree >= $minInDegree OR outDegree >= $minOutDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    inDegree,
    outDegree,
    inDegree + outDegree AS totalDegree
ORDER BY totalDegree DESC, txId ASC
LIMIT $limit;
```

## 7. Degree-distribution query for threshold selection

Run the incoming and outgoing forms separately. Do not choose a production threshold until the real graph is ingested.

Incoming distribution:

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS degree
RETURN
    percentileCont(degree, 0.50) AS p50,
    percentileCont(degree, 0.90) AS p90,
    percentileCont(degree, 0.95) AS p95,
    percentileCont(degree, 0.99) AS p99,
    max(degree) AS maxDegree,
    avg(degree) AS avgDegree;
```

For outgoing degree, replace `(source)-[:FLOW_TO]->(t)` with `(t)-[:FLOW_TO]->(target)` and count `DISTINCT target`.

## 8. Bounded transaction-chain query

**Question:** What bounded directed paths connect a known start transaction to a known endpoint?

```cypher
MATCH p = (source:Transaction {tx_id: $startTxId})
          -[:FLOW_TO*1..6]->
          (target:Transaction {tx_id: $endTxId})
WHERE length(p) <= $maxDepth
  AND all(n IN nodes(p)
          WHERE single(m IN nodes(p) WHERE m = n))
RETURN
    [n IN nodes(p) | n.tx_id] AS transactionChain,
    [n IN nodes(p) | n.classification] AS classifications,
    [n IN nodes(p) | n.time_step] AS timeSteps,
    length(p) AS hopCount
ORDER BY hopCount ASC
LIMIT $limit;
```

**Parameter validation:** Python must enforce `1 <= maxDepth <= 6` and a positive, bounded `limit`. `startTxId` and `endTxId` are passed as parameters, not interpolated into the query.

**Expected output:** one row per distinct qualifying path, including ordered transaction IDs and the number of relationships traversed.

### 8.1 Start-anchored downstream investigation

Use this variant when only the starting transaction is known. Unlike the preceding start-to-end query, it does not require `endTxId`.

```cypher
MATCH p = (source:Transaction {tx_id: $startTxId})
          -[:FLOW_TO*1..6]->
          (target:Transaction)
WHERE length(p) <= $maxDepth
  AND all(n IN nodes(p)
          WHERE single(m IN nodes(p) WHERE m = n))
RETURN
    [n IN nodes(p) | n.tx_id] AS transactionChain,
    [n IN nodes(p) | n.classification] AS classifications,
    [n IN nodes(p) | n.time_step] AS timeSteps,
    length(p) AS hopCount
ORDER BY hopCount ASC, transactionChain ASC
LIMIT $limit;
```

For the synthetic example, use:

- `startTxId = -900008`
- `maxDepth = 3`
- `limit = 20`

The expected paths are:

- `-900008 -> -900009` (1 hop)
- `-900008 -> -900009 -> -900010` (2 hops)

The query was rerun after the review changes. It returned exactly the two paths listed above on the isolated synthetic graph.

**Parameter validation:** Python must enforce `1 <= maxDepth <= 6` and a positive, bounded `limit`. Only `startTxId` is required and passed as a parameter for this query. No `endTxId` is used.

**Why it is bounded:** variable-length path counts can grow rapidly as depth and branching increase. The anchor IDs, maximum hop count, simple-node-path predicate, and result limit constrain this investigation query. The simple-node-path predicate is intended for small-depth investigation and should be measured with `PROFILE`.

**Boundary with Aymane's work:** this query is for targeted investigation and analysis. It is not a replacement for the generic multi-hop tracing feature. Confirm with Aymane whether the core tracing service already exposes the same path data; if so, reuse its output/interface rather than duplicating it.

**Temporal caution:** the query returns `time_step` values for inspection but does not enforce increasing time steps. Add a temporal predicate only after `dataset-exploration.md` confirms that `time_step` is ordered and that `FLOW_TO` should be temporally monotonic.

## 9. GDS graph projection and centrality queries

The following are proposed GDS procedure calls. They require the matching GDS plugin to be installed and available on the team's actual Neo4j server.

### 9.1 Directed graph projection

```cypher
CALL gds.graph.project(
    'chaintrace-synthetic-directed',
    'Transaction',
    { FLOW_TO: { orientation: 'NATURAL' } }
);
```

### 9.2 Degree centrality

Out-degree:

```cypher
CALL gds.degree.stream(
    'chaintrace-synthetic-directed',
    { orientation: 'NATURAL' }
)
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS outDegree
ORDER BY outDegree DESC, txId ASC
LIMIT $limit;
```

In-degree:

```cypher
CALL gds.degree.stream(
    'chaintrace-synthetic-directed',
    { orientation: 'REVERSE' }
)
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS inDegree
ORDER BY inDegree DESC, txId ASC
LIMIT $limit;
```

Total degree (GDS treats the projection as undirected for this run):

```cypher
CALL gds.degree.stream(
    'chaintrace-synthetic-directed',
    { orientation: 'UNDIRECTED' }
)
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS totalDegree
ORDER BY totalDegree DESC, txId ASC
LIMIT $limit;
```

### 9.3 Betweenness centrality

Exact run on the tiny test graph:

```cypher
CALL gds.betweenness.stream('chaintrace-synthetic-directed', { concurrency: 1 })
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS betweenness
ORDER BY betweenness DESC, txId ASC
LIMIT $limit;
```

Approximate run for a larger graph (choose `samplingSize` only after runtime/memory tests):

```cypher
CALL gds.betweenness.stream(
    'chaintrace-synthetic-directed',
    {
        samplingSize: $samplingSize,
        samplingSeed: $samplingSeed,
        concurrency: 2
    }
)
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS estimatedBetweenness
ORDER BY estimatedBetweenness DESC, txId ASC
LIMIT $limit;
```

Record whether the score is exact or sampled, the sampling size/seed, orientation, Neo4j version, GDS version, and runtime. Compare top-k stability across increasing sample sizes.

### 9.4 Recorded synthetic betweenness configuration

The isolated 16-node validation used the following parameters. This configuration was rerun after the review changes and returned the same raw scores recorded in Section 11.5.

```cypher
CALL gds.betweenness.stream(
    'chaintrace-synthetic-directed',
    {
        samplingSize: 16,
        samplingSeed: 42,
        concurrency: 1
    }
)
YIELD nodeId, score
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    score AS betweenness
ORDER BY betweenness DESC, txId ASC;
```

For the real dataset, sampling size and concurrency must be selected after resource testing. Do not assume a 16-node sample is adequate for a larger graph.

## 10. Community detection queries

Community detection is planned on a separate undirected projection, because the question is structural grouping regardless of transfer direction. The original stored `FLOW_TO` graph remains directed.

### 10.1 Undirected projection

```cypher
CALL gds.graph.project(
    'chaintrace-synthetic-undirected',
    'Transaction',
    { FLOW_TO: { orientation: 'UNDIRECTED' } }
);
```

### 10.2 Leiden (preferred candidate)

```cypher
CALL gds.leiden.stream(
    'chaintrace-synthetic-undirected',
    {
        gamma: 1.0,
        maxLevels: 10,
        concurrency: 1,
        randomSeed: 42
    }
)
YIELD nodeId, communityId
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    gds.util.asNode(nodeId).classification AS classification,
    communityId
ORDER BY communityId, txId;
```

### 10.3 Louvain (comparison baseline)

```cypher
CALL gds.louvain.stream(
    'chaintrace-synthetic-undirected',
    {
        maxLevels: 10,
        maxIterations: 10,
        concurrency: 1
    }
)
YIELD nodeId, communityId
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    gds.util.asNode(nodeId).classification AS classification,
    communityId
ORDER BY communityId, txId;
```

### 10.4 Classification distribution by community

Aggregate labels directly from the Leiden stream. This keeps the first planning iteration read-only and avoids persisting temporary community IDs on `Transaction` nodes.

```cypher
CALL gds.leiden.stream(
    'chaintrace-synthetic-undirected',
    {
        gamma: 1.0,
        maxLevels: 10,
        concurrency: 1,
        randomSeed: 42
    }
)
YIELD nodeId, communityId
WITH communityId, gds.util.asNode(nodeId) AS t
RETURN
    communityId,
    count(*) AS communitySize,
    sum(CASE WHEN t.classification = 'licit' THEN 1 ELSE 0 END) AS licitCount,
    sum(CASE WHEN t.classification = 'illicit' THEN 1 ELSE 0 END) AS illicitCount,
    sum(CASE WHEN t.classification = 'unknown' THEN 1 ELSE 0 END) AS unknownCount
ORDER BY communitySize DESC, communityId;
```

Replace the strings with the confirmed mapping. If classifications can be null or unmapped, add an explicit `unmappedCount` and choose the denominator deliberately (all nodes or classified nodes); document that choice.

## 11. Executed synthetic validation graph

The queries were tested against the following synthetic graph in an isolated Neo4j instance. The fixture uses negative integer IDs so it is distinct from the real dataset. Do not run this fixture in the shared ingestion database.

### 11.1 Create the synthetic nodes

```cypher
UNWIND [
  {tx_id: -900001, classification: 'licit',   time_step: 1},
  {tx_id: -900002, classification: 'unknown', time_step: 1},
  {tx_id: -900003, classification: 'illicit', time_step: 1},
  {tx_id: -900004, classification: 'licit',   time_step: 2},
  {tx_id: -900005, classification: 'unknown', time_step: 2},
  {tx_id: -900006, classification: 'licit',   time_step: 2},
  {tx_id: -900007, classification: 'illicit', time_step: 2},
  {tx_id: -900008, classification: 'licit',   time_step: 1},
  {tx_id: -900009, classification: 'unknown', time_step: 2},
  {tx_id: -900010, classification: 'illicit', time_step: 3},
  {tx_id: -900011, classification: 'licit',   time_step: 1},
  {tx_id: -900012, classification: 'licit',   time_step: 1},
  {tx_id: -900013, classification: 'illicit', time_step: 2},
  {tx_id: -900014, classification: 'unknown', time_step: 2},
  {tx_id: -900015, classification: 'licit',   time_step: 2},
  {tx_id: -900016, classification: 'illicit', time_step: 3}
] AS row
MERGE (t:Transaction {tx_id: row.tx_id})
SET t.classification = row.classification,
    t.time_step = row.time_step,
    t.features = [];
```

### 11.2 Create the directed relationships

```cypher
UNWIND [
  [-900001, -900004],
  [-900002, -900004],
  [-900003, -900004],
  [-900004, -900005],
  [-900004, -900006],
  [-900004, -900007],
  [-900008, -900009],
  [-900009, -900010],
  [-900011, -900012],
  [-900012, -900013],
  [-900013, -900011],
  [-900014, -900015],
  [-900015, -900016],
  [-900016, -900014],
  [-900013, -900014]
] AS edge
MATCH (source:Transaction {tx_id: edge[0]})
MATCH (target:Transaction {tx_id: edge[1]})
MERGE (source)-[:FLOW_TO]->(target);
```

### 11.3 Fan-in and fan-out checks

Fan-in, with a test threshold of `3`:

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
WHERE inDegree >= 3
RETURN t.tx_id AS txId,
       t.classification AS classification,
       t.time_step AS timeStep,
       inDegree
ORDER BY inDegree DESC, txId ASC;
```

Fan-out, with a test threshold of `3`:

```cypher
MATCH (t:Transaction)
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, count(DISTINCT target) AS outDegree
WHERE outDegree >= 3
RETURN t.tx_id AS txId,
       t.classification AS classification,
       t.time_step AS timeStep,
       outDegree
ORDER BY outDegree DESC, txId ASC;
```

Both queries returned transaction `-900004`, which had an in-degree of `3` and an out-degree of `3`.

### 11.4 Bounded chain check

The recorded chain started at transaction `-900008` and returned the path:

```text
-900008 -> -900009 -> -900010
```

| Transaction | Classification | Time step |
|---|---|---:|
| -900008 | licit | 1 |
| -900009 | unknown | 2 |
| -900010 | illicit | 3 |

The path contains two relationships. This validates the start-to-end chain result on the synthetic graph only.

The start-anchored downstream query was also rerun after the review changes with `startTxId = -900008`, `maxDepth = 3`, and `limit = 20`. It returned both of the following paths:

| Transaction chain | Hops | Classifications |
|---|---:|---|
| `-900008 -> -900009` | 1 | licit -> unknown |
| `-900008 -> -900009 -> -900010` | 2 | licit -> unknown -> illicit |

This confirms that the start-anchored query returns intermediate downstream paths as well as the longer path, without requiring an endpoint ID.

### 11.5 GDS projections and centrality

The directed and undirected projections used in the test were named:

- `chaintrace-synthetic-directed`: 16 nodes and 15 relationships.
- `chaintrace-synthetic-undirected`: 16 nodes and 30 relationships reported by GDS.

For transaction `-900004`, `gds.degree.stream` returned:

| Orientation | Interpretation | Score |
|---|---|---:|
| `NATURAL` | Out-degree | 3.0 |
| `REVERSE` | In-degree | 3.0 |
| `UNDIRECTED` | Total degree | 6.0 |

The Cypher counts matched these GDS results.

The directed betweenness test used `samplingSize: 16`, `samplingSeed: 42`, and `concurrency: 1`. Its highest observed raw scores were:

| Transaction | Classification | Score |
|---|---|---:|
| -900004 | licit | 9.0 |
| -900014 | unknown | 7.0 |
| -900013 | illicit | 7.0 |
| -900015 | licit | 4.0 |
| -900012 | licit | 4.0 |
| -900016 | illicit | 1.0 |
| -900011 | licit | 1.0 |
| -900009 | unknown | 1.0 |

The other eight transactions returned a score of `0.0`. These are raw scores from the test projection and are not risk probabilities.

### 11.6 Leiden and Louvain checks

Leiden was executed on `chaintrace-synthetic-undirected` with `gamma: 1.0`, `maxLevels: 10`, `concurrency: 1`, and `randomSeed: 42`. Louvain was executed on the same projection with `maxLevels: 10`, `maxIterations: 10`, and `concurrency: 1`.

Both algorithms returned the same partition on this graph:

| Community ID | Transaction IDs | Total | Licit | Illicit | Unknown |
|---:|---|---:|---:|---:|---:|
| 3 | -900001 to -900007 | 7 | 3 | 2 | 2 |
| 8 | -900008 to -900010 | 3 | 1 | 1 | 1 |
| 11 | -900011 to -900013 | 3 | 2 | 1 | 0 |
| 15 | -900014 to -900016 | 3 | 1 | 1 | 1 |
| **Total** |  | **16** | **7** | **5** | **4** |

The IDs assigned to communities are algorithm labels, not meaningful identifiers or risk classes. The matching partition is limited to this test graph and these settings.

## 12. Test environment and evidence

The validation ran in a separate local test container with the following configuration:

| Item | Observed value |
|---|---|
| Neo4j | `2026.10.1` |
| GDS | `2026.10.1` (`gds.version()` output) |
| GDS procedures | 470 procedures listed; degree, betweenness, Leiden, and Louvain procedures were available |
| Nodes | 16 |
| Stored directed relationships | 15 |
| Directed projection | 16 nodes, 15 relationships |
| Undirected projection | 16 nodes, 30 relationships reported by GDS |

The following tests completed successfully, including the reruns requested during the review:

- Fan-in and fan-out detection at threshold `3`.
- Start-to-end chain inspection and start-anchored downstream investigation from `-900008`; the latter returned both the one-hop and two-hop paths.
- GDS degree centrality in natural, reverse, and undirected orientations; results matched Cypher counts for `-900004`.
- Directed betweenness stream with the sampling settings listed above.
- Leiden and Louvain on the undirected projection.
- Aggregation of licit, illicit, and unknown counts by Leiden community.

This evidence applies only to the isolated synthetic test instance. The team's shared Neo4j configuration, full dataset, production thresholds, and full-dataset runtime/memory behaviour have not yet been validated. `PROFILE` measurements for the full graph remain pending ingestion and team approval.

## 13. Cleanup

After the validation run, drop the temporary GDS projections:

```cypher
CALL gds.graph.drop('chaintrace-synthetic-directed', false);
CALL gds.graph.drop('chaintrace-synthetic-undirected', false);
```

Delete the synthetic fixture only from its disposable test database. Do not run broad deletion queries against the shared project database.

## 14. Technical references

- Cypher variable-length paths: https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-paths/
- GDS graph projection: https://neo4j.com/docs/graph-data-science/current/management-ops/graph-creation/graph-project/
- GDS Degree Centrality: https://neo4j.com/docs/graph-data-science/current/algorithms/degree-centrality/
- GDS Betweenness Centrality: https://neo4j.com/docs/graph-data-science/current/algorithms/betweenness-centrality/
- GDS Louvain: https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/
- GDS Leiden: https://neo4j.com/docs/graph-data-science/current/algorithms/leiden/
- GDS Community/Enterprise editions: https://neo4j.com/docs/graph-data-science/current/introduction/
- GDS supported Neo4j versions: https://neo4j.com/docs/graph-data-science/current/installation/supported-neo4j-versions/
- NetworkX community algorithms: https://networkx.org/documentation/stable/reference/algorithms/community.html

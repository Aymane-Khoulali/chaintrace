# ChainTrace — Graph Investigation & Analytics Plan

**Workstream:** Option B — Graph Investigation & Analytics  
**Owner:** Mohamed Raiss  
**Branch:** `docs/graph-investigation-planning`  
**Status:** Planning draft with completed synthetic validation; full-dataset analysis is pending  
**Scope:** Query design and methodology only; no full-dataset analytics implementation in this phase.

---

## 1. Purpose and scope

This document defines the proposed methodology for investigating transaction-network structures and computing graph analytics for ChainTrace. It covers:

1. Suspicious-pattern analysis: fan-in, fan-out, and directed transaction chains.
2. Centrality analysis: degree and betweenness.
3. Community detection: Leiden as the preferred candidate, with Louvain as a comparison.
4. Validation, resource considerations, interpretation, and coordination boundaries.

The current deliverable is a technical plan. It does **not** implement algorithms on the full Elliptic dataset, modify the ingestion pipeline, or replace Aymane's core transaction-tracing functionality.

### 1.1 Responsibilities and scope boundary

- **Aymane:** graph architecture, system integration, and the general configurable multi-hop tracing functionality.
- **Ghizlane:** dataset validation, preprocessing, and ingestion pipeline.
- **Mohamed:** fan-in/fan-out investigation, targeted chain-pattern analysis, centrality, and community-detection design.
- **Aya:** SQL equivalence, query profiling, and benchmarking.

My chain queries should investigate or summarize specific structures. They must not duplicate the main upstream/downstream multi-hop tracing feature maintained by Aymane. The final interface between these workstreams should be agreed with Aymane before implementation.

## 2. Confirmed dataset and graph assumptions

The following items are taken from the current ChainTrace documentation and remain subject to final team approval where the architecture documents say `Proposed`.

### 2.1 Dataset facts from the initial exploration

| Item | Reported value |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |
| Numerical features per transaction | 165 |
| Local numerical features | 93 |
| Aggregated-neighborhood features | 72 |
| Time steps | 49 |
| Illicit | 4,545 (2.23%) |
| Licit | 42,019 (20.62%) |
| Unknown | 157,205 (77.15%) |

Ghizlane's report records zero missing IDs, duplicate transaction IDs, duplicate directed edges, self-loops, invalid edge endpoints, missing feature/classification values, or infinite feature values in the initial structural checks.

The first-10-time-step development subset contains 58,097 transactions and 71,732 relationships. Its illicit share among labelled transactions is reported as 4.20%, versus 9.76% for the full dataset's labelled transactions. This subset is useful for development and debugging, but it is **not representative of the full classification distribution**.

### 2.2 Proposed Neo4j model

The architecture and graph-mapping documents propose the following transaction-centric model:

```text
(:Transaction {
    tx_id: INTEGER,
    classification: STRING,  // "licit", "illicit", or "unknown"
    time_step: INTEGER,      // discrete period 1..49, not a timestamp
    features: LIST<FLOAT>   // ordered array of 165 anonymized values
})-[:FLOW_TO]->(:Transaction)
```

Relationship direction follows the source edge list: `txId1` is the source node and `txId2` is the destination node.

Classification normalization:

| Source `class` | Neo4j `classification` |
|---|---|
| `1` | `illicit` |
| `2` | `licit` |
| `unknown` | `unknown` |

**Important data limitations:**

- `time_step` is an ordered discrete period, not an exact transaction timestamp.
- Individual feature meanings are anonymized. The 93 local and 72 aggregated-neighborhood features must not be described as amounts, fees, wallet addresses, or timestamps.
- The edge list provides directed transaction relationships, but the documented schema does not provide payment amounts or wallet ownership.
- The aggregated-neighborhood feature values are not needed for the topology-based analyses in this plan. They should not be treated as relationship weights.
- `FLOW_TO` is the current architecture proposal. Older provisional text in the data dictionary mentions `TRANSFERS_TO`; this plan follows the newer graph-mapping/architecture proposal and requires confirmation if the ADR is changed.

## 3. Suspicious transaction-pattern analysis

These patterns are investigation indicators, not fraud classifications. A high degree or a long path can also occur in legitimate transaction activity.

### 3.1 Fan-in

**Definition:** a transaction has many distinct incoming neighbours.

For transaction `v`:

\[
InDegree(v) = |\{u : (u,v) \in E\}|
\]

**Proposed detection:** count distinct source transactions connected by incoming `FLOW_TO` relationships, then return transactions whose in-degree meets a configurable threshold.

**Potential investigative interpretation:** several upstream transactions converge on one transaction. This can be a collection/consolidation pattern and may warrant examining the source classifications, the time-step distribution, and the subsequent outgoing relationships.

**Limitations:** consolidation is not inherently illicit. The count does not represent value because the edge list has no payment-amount property. A fan-in count alone does not establish coordination, common ownership, or intent.

### 3.2 Fan-out

**Definition:** a transaction has many distinct outgoing neighbours.

\[
OutDegree(v) = |\{w : (v,w) \in E\}|
\]

**Potential investigative interpretation:** one transaction fans out to many downstream transactions. This may be consistent with distribution or splitting of flows and can be used to select a transaction for further downstream investigation.

**Limitations:** a high out-degree can also represent ordinary transaction activity. Without values and address ownership, the graph cannot establish the amounts received by each destination or whether destinations share an owner.

### 3.3 Directed transaction chains

**Definition:** a directed path of two or more `FLOW_TO` relationships, such as `A -> B -> C -> D`.

The analysis should focus on bounded, targeted path inspection and structural summaries. Aymane's general multi-hop tracing remains the primary feature for arbitrary upstream/downstream reachability.

Useful chain questions include:

- Does a selected transaction connect to another selected transaction within a small hop range?
- Are intermediate nodes simple pass-through candidates (for example, one incoming and one outgoing neighbour), or do they branch?
- Do the source and destination labels differ, and how many intermediate nodes have `unknown` labels?
- Are the time steps along a path consistent with the direction of the edge list?

A directed path is not proof of a single economic transfer being forwarded unchanged. The dataset describes transaction relationships, not an amount-preserving flow ledger.

### 3.4 Initial parameters and threshold strategy

| Parameter | Initial planning value | How it should be used |
|---|---:|---|
| `minInDegree` | 3 for toy-graph tests | Test parameter only; tune against the observed in-degree distribution later. |
| `minOutDegree` | 3 for toy-graph tests | Test parameter only; tune against the observed out-degree distribution later. |
| `maxDepth` | 2–4 hops for initial investigations | Keep path expansion bounded; compare a small set of fixed query templates. |
| `resultLimit` | 20 | Limit preview output; retain query parameters and counts for reproducibility. |
| `startTxId` | required for targeted paths | Anchor chain inspection to a known transaction rather than enumerating all paths. |

The threshold `3` is only a convenient value for a small synthetic validation graph. It is not a validated suspiciousness threshold for the Elliptic data. For the real graph, inspect the degree distribution first and evaluate candidate cut-offs such as the 95th and 99th percentiles. Record both the absolute degree and its percentile/rank.

**Cypher parameter note:** the upper and lower bounds in the legacy variable-length relationship syntax are part of the compiled query structure, not ordinary value parameters. Do not assume `[:FLOW_TO*1..$maxDepth]` is portable. Use a small allow-listed set of query templates for supported depths (for example 2, 3, and 4), selected by validated application configuration. Do not concatenate an arbitrary user-supplied string into Cypher.

### 3.5 Time-step handling

`time_step` values represent ordered periods 1–49, not exact timestamps. A separate validation should measure whether directed edges usually connect source nodes to equal or later time steps. Do not silently discard relationships or impose a temporal filter until this has been checked with the ingestion/data owner. A temporal inconsistency may reflect dataset semantics or preprocessing and should be reported rather than automatically interpreted as illicit behaviour.

## 4. Graph centrality analysis

Centrality scores describe a node's structural position in the selected graph projection. They do not describe criminality.

### 4.1 Degree centrality

Degree centrality counts adjacent relationships. Because `FLOW_TO` is directed, the analysis should keep three measures distinct:

- **Out-degree:** number of outgoing `FLOW_TO` relationships.
- **In-degree:** number of incoming `FLOW_TO` relationships.
- **Total degree:** incoming plus outgoing degree, calculated on an undirected orientation or by combining the two directed counts.

For this graph, raw degree counts are useful and easy to interpret. If a normalized score is required for comparison across differently sized graph samples, document the normalization formula and graph size used.

**Neo4j option:** Neo4j Graph Data Science (GDS) provides `gds.degree.stream`. On a directed projection, `orientation: 'NATURAL'` computes out-degree, `orientation: 'REVERSE'` computes in-degree, and `orientation: 'UNDIRECTED'` counts both directions. Confirm this behaviour against the installed GDS version before implementation.

### 4.2 Betweenness centrality

Betweenness centrality measures how frequently a node lies on shortest paths between pairs of other nodes. A high score can indicate a structural bridge between regions of the graph.

**Neo4j option:** GDS provides `gds.betweenness.stream`. The exact computation can be expensive because it evaluates shortest paths from a set of source nodes. GDS supports an approximate mode using `samplingSize` and `samplingSeed`:

- A larger sample generally gives a more accurate estimate but increases run time.
- A fixed seed makes sampling reproducible.
- Concurrency and sampling size affect memory use and run time.
- Record whether scores are exact or approximate; never compare them as if they were identical.

**Python validation option:** NetworkX `betweenness_centrality` supports a `k` source-node sample for an approximate calculation. It is suitable as an independent cross-check on small graphs and selected subgraphs, not an assumption that a full in-memory Python calculation will fit a standard laptop.

### 4.3 Interpretation

- A high out-degree node is a transaction with many direct downstream neighbours.
- A high in-degree node has many direct upstream neighbours.
- A high betweenness node lies on many shortest paths in the analysed graph and may connect otherwise weakly connected regions.
- A low score does not prove that a transaction is unimportant; the result depends on the selected graph, direction, component structure, and algorithm settings.

Centrality rankings should be inspected alongside labels, neighbouring nodes, time steps, component membership, and the original graph context. The score must not be used as an automatic illicit/licit decision.

## 5. Community detection

### 5.1 Purpose

Community detection groups nodes that are more densely connected to one another than to the rest of the selected network, according to an algorithm's objective. It can help analysts summarize transaction-network regions and then examine the classification composition of those regions.

### 5.2 Algorithm choice

**Preferred candidate: Leiden.** Neo4j GDS provides `gds.leiden.stream`. Leiden optimizes a modularity-based objective and introduces a refinement step intended to avoid some poorly connected communities that can occur with Louvain. It also requires sufficient memory, so its memory estimate and runtime should be checked before larger runs.

**Comparison baseline: Louvain.** Neo4j GDS provides `gds.louvain.stream`. Louvain is a widely used modularity-optimization method and is useful as a comparison for community count, modularity, community-size distribution, and stability.

Do not choose the algorithm solely because it returns a larger number of communities or a higher number of illicit labels. Compare algorithm settings and structural quality, then inspect the resulting groups.

### 5.3 Direction handling

`FLOW_TO` is directed and must remain directed for transaction-tracing and fan-in/fan-out analysis. Community analysis needs an explicit direction decision because a community summarizes connectivity rather than payment-flow direction.

**Initial proposal:** create a separate undirected GDS projection of the same `Transaction` nodes and `FLOW_TO` relationships for the first community-detection comparison. This deliberately ignores direction for community membership; it does not alter the stored graph or replace directed investigations. Record this choice in every result. If the team wants a directed community analysis, verify the selected GDS algorithm's directed-graph semantics and compare the results before changing the default.

No relationship weights are currently defined in the documented schema. Therefore the first analysis should be unweighted. Do not use a feature value as a relationship weight: the 165 node features are anonymized transaction/neighbourhood attributes and are not edge costs or transfer amounts.

### 5.4 Classification composition per community

Community assignment should be performed without using `classification` as an algorithm input. After the unsupervised assignment, aggregate the existing labels per community:

- community size;
- illicit count;
- licit count;
- unknown count;
- illicit share among labelled nodes only;
- unknown share among all nodes.

Keep `unknown` as its own category. For an illicit share, use `illicit / (licit + illicit)` and report the labelled denominator. Do not calculate `illicit / total` without stating that the unknown class is included in the denominator.

A community with a relatively high illicit share is a candidate for further investigation, not proof that all its members are illicit or coordinated.

### 5.5 Community evaluation

For each algorithm run, record:

- algorithm and GDS version;
- directed or undirected projection choice;
- random seed and resolution/algorithm parameters;
- node and relationship counts in the projection;
- community count and size distribution;
- modularity, where returned by the selected algorithm;
- run time and memory estimates/observations;
- classification composition, with unknown kept separate.

Repeat runs with fixed and varied seeds where practical. Community IDs are arbitrary labels and may change between runs; compare membership/group structure rather than expecting a specific numeric community ID.

## 6. Tooling and compatibility plan

### 6.1 Neo4j Community Edition and GDS

Neo4j Graph Data Science is a plugin that can be used with Neo4j Community Edition. GDS Community Edition includes the algorithms, but has a maximum concurrency of four CPU cores. On a self-managed server, the GDS plugin must be installed/configured; the fact that the database is Community Edition does not by itself prove that the GDS procedures are installed.

Before implementation:

1. Read the exact Neo4j image/version in `docker-compose.yml` or the team's deployment configuration.
2. Check that version against Neo4j's official GDS compatibility matrix.
3. Confirm that GDS procedures exist with `SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'gds.' RETURN name`.
4. Record the installed GDS version and verify the algorithms required by this plan.
5. Check graph projection and memory requirements before loading a large in-memory graph.

The isolated validation instance used for this workstream ran Neo4j `2026.10.1` with GDS `2026.10.1`; `gds.version()` returned `2026.10.1`, and the required degree, betweenness, Leiden, and Louvain procedures were available. This verifies the isolated test setup only. Compatibility with the team's shared/deployed Neo4j instance remains **unverified** until its image and plugin configuration are inspected.

### 6.2 Python 3.12

Candidate tooling:

- `neo4j` Python driver: database connectivity and parameterized Cypher execution.
- `graphdatascience`: Python client for invoking server-side GDS procedures. The current GDS Python-client installation documentation lists a Python range that includes Python 3.12; its client and driver versions must still be matched to the installed GDS/Neo4j server versions.
- `networkx`: small synthetic graph construction and independent checks for degree, betweenness, and Louvain.
- `igraph` plus `leidenalg`: possible Python-side Leiden comparison if the team needs an independent implementation; dependency/version compatibility should be checked before adding it to project requirements.

The primary production-sized graph algorithms should run in Neo4j GDS if the team's installation and hardware permit it. Python libraries are primarily for validation and cross-checking in this planning phase.

### 6.3 Resource strategy

The full graph has approximately 203.8k nodes and 234.4k directed relationships. The initial full-dataset feature DataFrame reported by Ghizlane uses about 130.20 MB in float32, but this is not an estimate of Neo4j storage or GDS in-memory graph size.

Recommended execution order after ingestion is approved:

1. Validate query correctness on a tiny synthetic graph.
2. Run initial algorithm checks on the first-10-time-step subset.
3. Record its non-representative class distribution when interpreting results.
4. Estimate graph memory and test on the full graph only if available RAM and runtime are acceptable.
5. For betweenness, begin with a small sampling size and fixed seed; increase the sample only after measuring runtime and memory.
6. Keep one analytical algorithm run at a time on a student laptop; use conservative concurrency.

## 7. Synthetic validation

The planned query and algorithm checks were executed on a small synthetic graph in a separate, isolated Neo4j instance. No Elliptic records were loaded, and no full-dataset analysis was performed.

### 7.1 Test environment

| Item | Observed value |
|---|---|
| Neo4j | `2026.10.1` |
| Graph Data Science | `2026.10.1` |
| GDS procedures | 470 procedures returned by `SHOW PROCEDURES` |
| Nodes | 16 `Transaction` nodes |
| Stored directed relationships | 15 `FLOW_TO` relationships |
| Test identifiers | Negative integer IDs from `-900001` to `-900016` |
| Database | Isolated test container; separate from the team's ingestion database |

The container was configured with a separate data volume and local ports. The negative IDs were used to keep the synthetic test records distinct from the dataset's positive transaction IDs.

### 7.2 Synthetic graph contents

The test graph contains four small structures:

- A convergence/branching node `-900004`, with three incoming and three outgoing neighbours.
- A two-hop chain `-900008 -> -900009 -> -900010`.
- A directed three-node cycle on `-900011`, `-900012`, and `-900013`.
- A directed three-node cycle on `-900014`, `-900015`, and `-900016`.
- An additional edge `-900013 -> -900014` joining the two cycles in the undirected projection.

The graph contains all three classifications: `licit`, `illicit`, and `unknown`. The test classification values were set directly for validation and do not represent newly inferred labels.

### 7.3 Suspicious-pattern query results

With `minInDegree = 3`, the fan-in query returned transaction `-900004`:

| Transaction | Classification | Time step | In-degree |
|---|---|---:|---:|
| -900004 | licit | 2 | 3 |

With `minOutDegree = 3`, the fan-out query returned the same transaction:

| Transaction | Classification | Time step | Out-degree |
|---|---|---:|---:|
| -900004 | licit | 2 | 3 |

The chain query starting from `-900008` returned:

| Order | Transaction | Classification | Time step |
|---:|---:|---|---:|
| 1 | -900008 | licit | 1 |
| 2 | -900009 | unknown | 2 |
| 3 | -900010 | illicit | 3 |

The path contains two relationships (two hops). It is a structural path in the synthetic graph, not evidence of an amount-preserving transfer.

### 7.4 Degree and betweenness results

For transaction `-900004`, the Cypher and GDS degree calculations agreed:

| Measure | GDS orientation | Result |
|---|---|---:|
| Out-degree | `NATURAL` | 3 |
| In-degree | `REVERSE` | 3 |
| Total degree | `UNDIRECTED` | 6 |

The directed betweenness stream was run with `samplingSize = 16`, `samplingSeed = 42`, and `concurrency = 1`. The highest observed raw scores were:

| Transaction | Classification | Betweenness score |
|---|---|---:|
| -900004 | licit | 9.0 |
| -900014 | unknown | 7.0 |
| -900013 | illicit | 7.0 |
| -900015 | licit | 4.0 |
| -900012 | licit | 4.0 |
| -900016 | illicit | 1.0 |
| -900011 | licit | 1.0 |
| -900009 | unknown | 1.0 |

The other eight nodes had a score of `0.0`. These are raw scores from this directed synthetic graph; they are not normalized risk indicators and must not be interpreted as illicitness probabilities.

### 7.5 Community detection results

Two separate GDS projections were created:

| Projection | Nodes | Relationships reported by GDS |
|---|---:|---:|
| `chaintrace-synthetic-directed` | 16 | 15 |
| `chaintrace-synthetic-undirected` | 16 | 30 |

Leiden was run on the undirected projection with `gamma = 1.0`, `maxLevels = 10`, `concurrency = 1`, and `randomSeed = 42`. Louvain was also run on the same undirected projection with `maxLevels = 10`, `maxIterations = 10`, and `concurrency = 1`.

Both algorithms returned the same four groups on this test graph. The classification distribution returned by the Leiden aggregation query was:

| Community ID | Total transactions | Licit | Illicit | Unknown |
|---:|---:|---:|---:|---:|
| 3 | 7 | 3 | 2 | 2 |
| 8 | 3 | 1 | 1 | 1 |
| 11 | 3 | 2 | 1 | 0 |
| 15 | 3 | 1 | 1 | 1 |
| **Total** | **16** | **7** | **5** | **4** |

The observed membership was:

- Community 3: `-900001` to `-900007`.
- Community 8: `-900008` to `-900010`.
- Community 11: `-900011` to `-900013`.
- Community 15: `-900014` to `-900016`.

Community IDs are arbitrary algorithm-generated identifiers. The matching Leiden/Louvain partition is an observation about this one synthetic graph and these settings; it does not establish that the algorithms will agree on the full dataset.

### 7.6 Validation scope and remaining work

The executed tests confirm that the selected fan-in, fan-out, bounded-chain, degree, betweenness, Leiden, Louvain, and community-classification queries ran successfully on the isolated synthetic graph. They do not validate full-dataset runtime, memory use, production thresholds, or the team's shared Neo4j deployment.

The next validation stage depends on Ghizlane's ingestion pipeline and team approval. Only then should a development subset be used, followed by full-dataset analysis if resources permit. The first-10-time-step subset remains non-representative of the complete class distribution.

## 8. Query optimization and architecture considerations

- Reuse the existing unique constraint/index on `Transaction.tx_id` for selective starting-node lookup; do not add a redundant index on the same key.
- Consider `classification` and `time_step` range indexes only for selective filters that are part of the actual workload. Their benefit must be measured with `EXPLAIN`/`PROFILE`; indexes do not automatically accelerate adjacency traversal.
- Keep fan-in/fan-out queries to one-hop aggregation and return only required fields.
- Always bound path expansion and anchor path inspection to selected starting/ending transaction IDs where possible.
- Apply `LIMIT` to result previews, but do not mistake a limited result set for a complete count.
- Use `count(DISTINCT neighbour)` when the question is about distinct neighbouring transactions. The initial dataset exploration reports no duplicate directed edges, but `DISTINCT` makes the intended measure explicit and protects the query if ingestion later changes.
- Use GDS named graph projections to restrict algorithms to the `Transaction` label and `FLOW_TO` relationship type. Drop projections after the analysis when no longer needed to release memory.
- Avoid writing centrality or community properties back to all persisted nodes until the team has agreed on property names, lifecycle, and reproducibility. Prefer `stream` mode for initial analysis.
- Keep Aymane's general multi-hop tracing API as the single source of truth for generic reachability. My chain-pattern analysis should consume its bounded results or use narrowly defined investigative queries agreed with Aymane.

## 9. Interpretation and limitations

1. Network patterns and centrality are heuristics for investigation, not labels or proof of criminal activity.
2. Unknown labels are not negative examples and must remain separate in all summaries.
3. The dataset is strongly imbalanced: only 2.23% of all transactions are labelled illicit in the reported full dataset.
4. The first-10-time-step subset has a different labelled class distribution and must not be used to claim full-dataset prevalence.
5. The edge list does not provide transfer amounts, transaction timestamps, wallet ownership, or proof that a flow is value-preserving.
6. `time_step` is a discrete period and must not be presented as an exact date/time.
7. The 165 features are anonymized and include neighbourhood-aggregated features; their semantic meaning is not known from the data dictionary.
8. Betweenness is computationally expensive and approximate runs must be labelled as approximate.
9. Community membership depends on projection direction, algorithm, resolution, seed, and graph sample. It is not a ground-truth entity cluster.
10. Correlation between a community and illicit labels does not prove collusion, common ownership, or illicit intent.

## 10. Decisions requiring team confirmation

Before the implementation phase, confirm with Aymane and Ghizlane:

1. The final approval status of ADR-001 and the `FLOW_TO` relationship direction.
2. Exact Neo4j version/image and GDS plugin version available in the team's environment.
3. Whether the first community-analysis baseline should use an undirected projection (recommended here) and whether a directed comparison is required.
4. Whether the first-10-time-step subset is the agreed development target for synthetic-to-ingestion integration tests.
5. Whether chain investigation should call Aymane's tracing component or use a dedicated bounded query, to avoid duplicate functionality.
6. Whether any centrality/community outputs should be persisted, and under what property names.
7. How the analytical outputs should be exposed to the system integration layer.

## 11. References

### ChainTrace project documents

- `docs/requirements.md`
- `docs/dataset-exploration.md`
- `docs/data_dictionary.md`
- `docs/architecture.md`
- `docs/graph-mapping.md`
- `docs/schema-design.md`
- `docs/decisions/001-transaction-graph-model.md` (on `feat/graph-architecture`)

### Official technical documentation

- Neo4j GDS Community Edition and editions: https://neo4j.com/docs/graph-data-science/current/introduction/
- GDS installation on Neo4j Server: https://neo4j.com/docs/graph-data-science/current/installation/neo4j-server/
- GDS / Neo4j compatibility matrix: https://neo4j.com/docs/graph-data-science/current/installation/supported-neo4j-versions/
- GDS Python client installation and version compatibility: https://neo4j.com/docs/graph-data-science-client/current/installation/
- GDS Degree Centrality: https://neo4j.com/docs/graph-data-science/current/algorithms/degree-centrality/
- GDS Betweenness Centrality: https://neo4j.com/docs/graph-data-science/current/algorithms/betweenness-centrality/
- GDS Louvain: https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/
- GDS Leiden: https://neo4j.com/docs/graph-data-science/current/algorithms/leiden/
- Cypher parameters: https://neo4j.com/docs/cypher-manual/current/syntax/parameters/
- Cypher variable-length paths: https://neo4j.com/docs/cypher-manual/current/patterns/reference/variable-length-paths/
- NetworkX betweenness centrality: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.centrality.betweenness_centrality.html
- NetworkX Louvain communities: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html

---

**Status note:** The synthetic validation was completed successfully in an isolated Neo4j `2026.10.1` / GDS `2026.10.1` test instance. The shared project deployment has not yet been checked, and full-dataset analytics and performance profiling remain pending the ingestion pipeline and team approval.

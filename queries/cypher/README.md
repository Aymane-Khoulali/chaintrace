
# ChainTrace — Graph Analytics Cypher Queries

**Workstream:** Option B — Graph Investigation & Analytics  
**Owner:** Mohamed Raiss

## 1. Purpose

This directory contains reusable Cypher queries for Bitcoin transaction graph investigation and analytics.

The scripts cover:
- Fan-in and fan-out detection
- Transaction degree analysis
- Bounded transaction-chain investigation
- Degree and betweenness centrality
- Leiden and Louvain community detection
- Classification distribution by community

## 2. Graph model

The queries use the proposed ChainTrace graph model:

```text
(:Transaction {
    tx_id,
    classification,
    time_step,
    features
})-[:FLOW_TO]->(:Transaction)
```

The `FLOW_TO` relationship preserves the source-to-destination direction.

## 3. Directory structure

```text
cypher/
├── README.md
├── patterns/
│   ├── fan_in.cypher
│   ├── fan_out.cypher
│   ├── degree_summary.cypher
│   ├── degree_distribution.cypher
│   ├── chain_start_to_end.cypher
│   └── chain_start_anchored.cypher
├── centrality/
│   ├── project_directed.cypher
│   ├── degree_out.cypher
│   ├── degree_in.cypher
│   ├── degree_total.cypher
│   └── betweenness.cypher
└── communities/
    ├── project_undirected.cypher
    ├── leiden.cypher
    ├── louvain.cypher
    └── classification_distribution.cypher
```

## 4. Requirements

- Neo4j database containing `Transaction` nodes.
- Imported `FLOW_TO` relationships.
- Classification values: `licit`, `illicit`, `unknown`.
- Neo4j Graph Data Science (GDS) installed.

## 5. Execution order

### A. Transaction patterns

Execute the queries in `patterns/`:

1. `fan_in.cypher`
2. `fan_out.cypher`
3. `degree_summary.cypher`
4. `degree_distribution.cypher`
5. `chain_start_to_end.cypher`
6. `chain_start_anchored.cypher`

### B. Directed centrality

1. Execute `centrality/project_directed.cypher`.
2. Execute `degree_out.cypher`.
3. Execute `degree_in.cypher`.
4. Execute `degree_total.cypher`.
5. Execute `betweenness.cypher`.

Required projection: `chaintrace-directed`.

### C. Community detection

1. Execute `communities/project_undirected.cypher`.
2. Execute `leiden.cypher`.
3. Execute `louvain.cypher`.
4. Execute `classification_distribution.cypher`.

Required projection: `chaintrace-undirected`.

## 6. Query parameters

| Parameter | Purpose |
|---|---|
| `minInDegree` | Minimum incoming degree |
| `minOutDegree` | Minimum outgoing degree |
| `startTxId` | Starting transaction ID |
| `endTxId` | Destination transaction ID |
| `maxDepth` | Maximum path depth (1–6) |
| `limit` | Maximum number of returned records |
| `samplingSize` | Betweenness sampling size |
| `samplingSeed` | Reproducibility seed |

The start-to-end query requires both `startTxId` and `endTxId`. The start-anchored query requires only `startTxId`.

Validate path depth and result limits before execution. Sampling and detection thresholds must be selected according to dataset size and available resources.

## 7. GDS projection management

GDS projections are in-memory graph objects. Recreate them after a Neo4j restart.

After analysis, and only when no query is using them, the projections can be removed with:

```cypher
CALL gds.graph.drop('chaintrace-directed', false);
CALL gds.graph.drop('chaintrace-undirected', false);
```

Dropping a projection does not delete stored transaction nodes or relationships.

## 8. Interpretation and limitations

- Fan-in and fan-out are structural indicators, not proof of illicit activity.
- Degree and betweenness measure graph structure, not transaction value.
- Community IDs are algorithm-generated labels.
- Unknown classifications must remain a separate category.
- Community membership does not prove common ownership or criminal coordination.
- The documented dataset does not provide transaction amounts or wallet ownership.

Classification is used for interpreting community results, not as an input to the community detection algorithms.

## 9. Validation status

The query designs and GDS procedures were tested in an isolated synthetic Neo4j 2026.10.1 / GDS 2026.10.1 environment.

The synthetic validation graph contained 16 transactions and 15 directed relationships.

Validation against the Elliptic development subset and full dataset, as well as performance measurements, remains pending the team's ingestion pipeline.

## 10. Safety

- Run queries against the intended database only.
- Do not execute synthetic fixture creation scripts against the shared project database.
- Coordinate real-dataset analysis with the project team.

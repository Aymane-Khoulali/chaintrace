# ChainTrace — Validated Graph Schema and Indexing Strategy

**Status:** Implemented and validated on the development subset
**Owner:** Aymane Khoulali
**Primary database:** Neo4j Community Edition
**Last reviewed:** 2026-11-22

## 1. Overview

ChainTrace uses a transaction-centric property graph derived
from the Elliptic Bitcoin Transaction Dataset.

The implemented development subset covers time steps 1–10:

| Metric | Verified count |
|---|---:|
| Transaction nodes | 58,097 |
| Directed FLOW_TO relationships | 71,732 |

The schema is designed around transaction lookup, directed
multi-hop tracing, structural analysis, and graph algorithms.

## 2. Transaction Node Model

Every transaction is stored as a node labeled `Transaction`.

| Property | Type | Description |
|---|---|---|
| `tx_id` | Integer | Unique transaction identifier |
| `classification` | String | illicit, licit, or unknown |
| `time_step` | Integer | Dataset period |
| `features` | Numeric array | 165 anonymized numerical features |

The classification values are normalized from the source:

- `1` becomes `illicit`.
- `2` becomes `licit`.
- `unknown` remains `unknown`.

All 58,097 imported transactions were previously verified
to contain feature arrays of length 165.

The time-step range was verified as 1–10.

The numeric features must not be interpreted as known
payment amounts or wallet identifiers.

## 3. Directed Relationship Model

The implemented relationship pattern is:

```cypher
(:Transaction)-[:FLOW_TO]->(:Transaction)
```

A source record `(txId1, txId2)` becomes:

```text
(txId1)-[:FLOW_TO]->(txId2)
```

Relationship direction is preserved.

The validated development subset contains 71,732 directed
FLOW_TO relationships.

The ingestion validation checks endpoint integrity and
avoids unintended duplicate directed relationships.

## 4. Implemented Uniqueness Constraint

The ingestion pipeline creates:

```cypher
CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

This constraint was verified in the active Neo4j database.

It provides transaction identity uniqueness for nodes
carrying the `tx_id` property.

The Python preprocessing validation additionally rejects
missing and invalid source identifiers.

The uniqueness constraint is not, by itself, a guarantee
that every possible Transaction node has a `tx_id` value.

## 5. Implemented Indexes

The active Neo4j database was inspected using:

```cypher
SHOW CONSTRAINTS;
SHOW INDEXES;
```

The ChainTrace-specific index verified was:

| Name | Type | Property | State |
|---|---|---|---|
| `transaction_id_unique` | RANGE | `Transaction.tx_id` | ONLINE |

This supporting index is managed by Neo4j as part of
the uniqueness constraint.

Creating an additional standalone range index on
`Transaction.tx_id` is unnecessary for the current design.

The active database also contains Neo4j token lookup
indexes and an unrelated Facility uniqueness constraint.

The Facility constraint belongs to a separate graph
present in the same local database, not ChainTrace.

## 6. Candidate Indexes — Not Implemented

Two candidate property indexes were considered.

### Classification

```cypher
CREATE RANGE INDEX transaction_classification_idx IF NOT EXISTS
FOR (t:Transaction)
ON (t.classification);
```

Potential use: selecting transactions by classification.

### Time step

```cypher
CREATE RANGE INDEX transaction_time_step_idx IF NOT EXISTS
FOR (t:Transaction)
ON (t.time_step);
```

Potential use: filtering particular temporal periods.

Neither candidate index was installed in the verified
local Neo4j schema.

They remain design alternatives rather than implemented
optimizations.

Their usefulness must be evaluated through representative
queries and execution plans before adoption.

## 7. Query-Driven Design

| Query pattern | Graph strategy |
|---|---|
| Transaction lookup | Match unique `tx_id` |
| Incoming flows | Traverse incoming `FLOW_TO` |
| Outgoing flows | Traverse outgoing `FLOW_TO` |
| Multi-hop tracing | Bounded directed relationship traversal |
| Fan-in | Count distinct incoming neighbors |
| Fan-out | Count distinct outgoing neighbors |
| Chains | Bounded path matching |
| Degree centrality | Cypher or GDS algorithm |
| Betweenness centrality | Sampled GDS algorithm |
| Communities | Leiden and Louvain GDS algorithms |

The graph model directly represents relationships
needed by the investigation workload.

## 8. Constraints and Query Performance

Indexes can improve suitable selective property lookups.

They do not automatically accelerate every traversal,
aggregation, or graph algorithm.

Indexing also introduces storage and update costs.

The implemented transaction uniqueness constraint provides
both identity enforcement and indexed lookup support.

Further indexing decisions should be based on measured
query profiles and representative workloads.

## 9. Data Integrity Validation

The ingestion and independent validation processes cover:

- Unique transaction identifiers
- Valid classification values
- Valid time-step bounds
- Exactly 165 numerical features per transaction
- Valid directed relationship endpoints
- Duplicate relationship checks
- Expected imported node and edge counts
- PostgreSQL/Neo4j transaction equivalence
- PostgreSQL/Neo4j directed-edge equivalence

The independent cross-database validation confirmed:

| Check | Result |
|---|---|
| Transactions | 58,097 in each database |
| Relationships | 71,732 in each database |
| Transaction sets | Identical under the validator |
| Directed-edge sets | Identical |
| Feature sample | 200 matched |

The feature-vector check was sampled rather than exhaustive.

## 10. Reproducibility

Relevant files:

- `src/ingestion/preprocess.py`
- `src/ingestion/validate.py`
- `src/ingestion/load_neo4j.py`
- `src/ingestion/run_ingestion.py`
- `docs/graph-mapping.md`
- `docs/ingestion-guide.md`
- `docs/evidence/local/2026-11-22-reproducibility.md`

The initial ingestion runner refuses to ingest when
Transaction/FLOW_TO records already exist.

A fresh database or explicitly controlled loading workflow
is required for a clean reproduction.

Do not clear an existing graph without first identifying
and preserving unrelated data.

## 11. Limitations and Future Improvements

- The validated database contains only time steps 1–10.
- The graph model does not identify real-world wallets.
- Anonymized features have limited interpretation.
- Additional property indexes require measured justification.
- Graph algorithms can require significant memory.
- Unbounded path enumeration can be computationally expensive.
- Production deployment, replication, and distributed
  operation are outside the implemented scope.

## 12. References

- `docs/architecture.md`
- `docs/requirements.md`
- `docs/graph-mapping.md`
- `docs/evidence/phase4-real-data-analytics.md`
- `docs/benchmark-methodology.md`
- `docs/benchmark-results.md`

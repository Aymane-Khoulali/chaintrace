# ChainTrace — Schema, Constraints & Indexing Strategy

**Status:** Proposed — pending dataset validation
**Owner:** Aymane Khoulali
**Database:** Neo4j Community Edition

## 1. Graph Schema

Node label: `Transaction`

Proposed node properties:
- `tx_id`: unique transaction identifier
- `classification`: licit, illicit, unknown
- `time_step`: dataset time step
- `features`: numeric attributes; storage strategy TBD

Relationship type: `FLOW_TO`

Pattern:
(:Transaction)-[:FLOW_TO]->(:Transaction)

Relationship direction will match the Elliptic edge list.

## 2. Uniqueness Constraint

Every transaction identifier should be unique.

Proposed Cypher:

```cypher
CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

This constraint prevents duplicate transaction identifiers
when the property is present.

Neo4j creates a supporting index for this uniqueness
constraint, so a separate index on `tx_id` is unnecessary.

Missing identifiers must be rejected by the Python validation
pipeline because a uniqueness constraint alone does not
require the property to exist.

## 3. Candidate Indexes

### Classification index

```cypher
CREATE RANGE INDEX transaction_classification_idx IF NOT EXISTS
FOR (t:Transaction)
ON (t.classification);
```

Candidate use case:
- Filtering transactions by classification.

We must measure whether the index provides meaningful
benefits before including it in the final schema.

### Time-step index

```cypher
CREATE RANGE INDEX transaction_time_step_idx IF NOT EXISTS
FOR (t:Transaction)
ON (t.time_step);
```

Candidate use case:
- Selecting transactions from particular temporal steps.

Index usefulness depends on the final query workload
and the selectivity of the data.

## 4. Query Design

| Query | Proposed strategy |
|---|---|
| Transaction lookup | Indexed `tx_id` match |
| Incoming flows | Traverse incoming `FLOW_TO` |
| Outgoing flows | Traverse outgoing `FLOW_TO` |
| Multi-hop tracing | Bounded directed traversal |
| Illicit-neighborhood investigation | Indexed starting-node lookup, then traversal |
| Fan-in | Count incoming relationships |
| Fan-out | Count outgoing relationships |
| Transaction chains | Bounded path matching |
| Centrality | Graph algorithms / supported alternative |
| Communities | Graph algorithms / supported alternative |

## 5. Query Profiling Plan

For representative queries:

1. Run `EXPLAIN` to inspect the planned operators.
2. Run `PROFILE` to inspect actual execution behavior.
3. Record query parameters and dataset size.
4. Measure repeated execution times.
5. Evaluate at least one indexing or modeling choice.
6. Compare the results and interpret differences.

`EXPLAIN` and `PROFILE` will not be run on the
production-sized graph until ingestion is ready.

## 6. Indexing Trade-offs

Advantages:
- Faster selective property lookups where useful.
- Efficient transaction identifier matching.
- Potential performance improvements for filtered queries.

Costs:
- Additional storage.
- Index maintenance during writes.
- Some indexes may be unused or provide little benefit.

Indexes are not assumed to accelerate relationship traversal
itself; they primarily assist suitable property lookups.

## 7. Graph Integrity

The ingestion pipeline must verify:
- Transaction identifiers are present and unique.
- Relationship endpoints reference existing transactions.
- Classification values follow the agreed mapping.
- No unintended duplicate relationships are introduced.
- Imported node and relationship counts match expectations.

## 8. Pending Decisions

- Confirm actual identifier types with Ghizlane.
- Confirm feature representation.
- Decide whether a subset is needed.
- Validate candidate indexes through PROFILE.
- Select traversal bounds and output limits.
- Confirm algorithm compatibility with Neo4j Community.
- Review SQL query equivalence with Aya.

## 9. Implementation Status

This document contains proposed Cypher schema statements.

No schema constraints or indexes have been applied as part
of this design step.

The final schema will be implemented after dataset validation
and team review.

## Elliptic Dataset Mapping Update

The initial architecture has been refined using Ghizlane's
validated Elliptic dataset exploration.

The proposed common mapping is:

- Node label: `Transaction`
- Unique identifier: `tx_id` (integer; source: `txId`)
- Classification: `classification` (source: `class`)
- Time step: `time_step` (integer; 1 through 49)
- Features: `features` (ordered array of 165 numeric values)
- Relationship: directed `FLOW_TO` (source: `txId1` to `txId2`)

Classification values are normalized as follows:

- Source `1` becomes `illicit`.
- Source `2` becomes `licit`.
- Source `unknown` remains `unknown`.

Array position 0 corresponds to `feature_1`;
position 164 corresponds to `feature_165`.

For initial development, time steps 1–10 provide a
58,097-node and 71,732-relationship subset.

Full-dataset evaluation is preferred if resource testing
confirms feasibility.

The mapping is documented in `docs/graph-mapping.md`.

**Status:** Proposed for team review and ingestion validation.

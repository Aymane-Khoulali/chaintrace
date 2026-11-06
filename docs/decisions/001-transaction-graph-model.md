# ADR-001 — Transaction Graph Model

**Status:** Proposed
**Owner:** Aymane Khoulali
**Project:** ChainTrace

## Context

ChainTrace investigates directed relationships between Bitcoin
transactions using the Elliptic dataset.

The system must support identifier lookup, incoming and outgoing
relationships, bounded multi-hop tracing, structural pattern
analysis, centrality, and community detection.

The design must remain reproducible and practical on a
standard student laptop.

## Decision

Use a transaction-centric property graph in Neo4j.

### Nodes

Each transaction will be represented by a node labeled
`Transaction`.

Proposed properties:
- `tx_id`: unique transaction identifier
- `classification`: licit, illicit, unknown
- `time_step`: temporal step
- `features`: numerical attributes, storage strategy TBD

### Relationships

Use directed `FLOW_TO` relationships:

(:Transaction)-[:FLOW_TO]->(:Transaction)

The relationship direction follows the dataset edge list.

## Alternatives Considered

### Alternative A — Address-Centric Graph

Model Bitcoin wallet addresses as nodes and transactions
as relationships.

Rejected for the current dataset because the Elliptic
transaction graph provides transaction identifiers and
transaction-to-transaction relationships, rather than a
complete wallet-address ownership graph.

An address-centric model would require additional source
data and assumptions that are not justified here.

### Alternative B — Two-Layer Transaction/Address Graph

Create separate Transaction and Address node types, with
relationships connecting addresses to transactions.

Not selected because the required address-level data
is not provided by the planned source dataset.

This approach may be revisited if a suitable additional
data source becomes available.

### Alternative C — Relational-Only Model

Store transactions and payment-flow relationships in
relational tables and query them through SQL joins.

Not selected as the primary implementation because
ChainTrace requires frequent variable-depth graph
traversals and structural network investigations.

However, relational databases provide useful strengths
for tabular reporting, referential constraints, and
well-structured analytical queries.

A PostgreSQL model will be implemented as a comparison
baseline rather than being dismissed as universally slower.

## Key Trade-offs

### Advantages

- Direct representation of transaction connectivity.
- Natural incoming/outgoing relationship traversal.
- Support for variable-depth graph investigations.
- Compatibility with graph analysis workflows.

### Limitations

- Deep path enumeration may be computationally expensive.
- Graph algorithms may require additional memory.
- Some analytical aggregations may be simpler in SQL.
- Unknown labels cannot be interpreted as confirmed illicit.
- Source data does not establish real-world identities.

## Consequences

- The ingestion pipeline must preserve unique transaction IDs.
- Relationship endpoints must reference valid nodes.
- The graph should support directed traversals.
- Classification must remain available for filtering.
- Indexing and query profiling must be evaluated.
- Graph and SQL query semantics must be equivalent
  in benchmarking experiments.

## Validation Required

Before accepting this ADR:

1. Verify actual Elliptic CSV structure and identifiers.
2. Review data-quality findings with Ghizlane.
3. Confirm investigation requirements with Mohamed.
4. Confirm SQL comparison feasibility with Aya.
5. Validate representative graph queries after ingestion.

## Decision Review

This ADR remains proposed until dataset exploration and
team review confirm its assumptions.

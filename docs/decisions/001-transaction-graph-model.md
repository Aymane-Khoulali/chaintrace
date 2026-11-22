# ADR-001 — Transaction-Centric Graph Model

**Status:** Accepted
**Date accepted:** 2026-11-22
**Owner:** Aymane Khoulali
**Project:** ChainTrace

## 1. Context

ChainTrace investigates directed relationships between Bitcoin
transactions using the Elliptic Bitcoin Transaction Dataset.

The required workload includes:

- Transaction lookup by identifier
- Incoming and outgoing relationship tracing
- Bounded multi-hop exploration
- Fan-in and fan-out analysis
- Transaction-chain investigations
- Degree and betweenness centrality
- Community detection
- Comparison with equivalent relational SQL queries

The architecture must remain reproducible and practical on
student hardware.

The source dataset contains transaction records, anonymized
numerical attributes, classification labels, temporal periods,
and directed relationships between transactions.

It does not provide a complete mapping of transaction IDs
to real-world wallet ownership or individual identities.

## 2. Decision

Adopt a transaction-centric property graph in Neo4j.

### Nodes

Each transaction is represented by:

    (:Transaction)

Properties:

| Property | Representation |
|---|---|
| `tx_id` | Unique integer identifier |
| `classification` | illicit, licit, unknown |
| `time_step` | Integer dataset period |
| `features` | Ordered array of 165 numeric values |

Source classification values are normalized:

- `1` becomes `illicit`.
- `2` becomes `licit`.
- `unknown` remains `unknown`.

### Relationships

Directed transaction relationships are represented by:

    (:Transaction)-[:FLOW_TO]->(:Transaction)

Direction is inherited from the Elliptic source edge list.

No wallet ownership, transferred amount, or real-world identity
is inferred from this relationship.

### Identity and indexing

A Neo4j uniqueness constraint is enforced on `Transaction.tx_id`.

The associated supporting index enables indexed transaction
identifier lookups.

Additional classification or time-step indexes are not
part of the verified implementation.

## 3. Alternatives Considered

### Alternative A — Address-Centric Graph

Represent wallet addresses as nodes and payments as relationships.

**Decision:** Rejected for the current implementation.

The validated Elliptic input provides transaction-to-transaction
relationships rather than sufficient address ownership data.

Introducing address-level nodes would require unsupported
assumptions or additional datasets.

### Alternative B — Transaction/Address Two-Layer Graph

Represent separate transaction and address entities with
relationships connecting them.

**Decision:** Not selected.

The source data does not establish the address-level mapping
needed to support this representation reliably.

This alternative could be reconsidered with additional
verified data.

### Alternative C — Relational-Only Model

Represent transactions and their directed relationships
using PostgreSQL tables and SQL joins.

**Decision:** Not selected as the primary architecture.

Variable-depth tracing and structural investigations are
naturally represented as graph traversals.

However, PostgreSQL remains a meaningful baseline for
query correctness, performance comparison, and relational
design evaluation.

The decision does not assume Neo4j is faster for every query.

## 4. Consequences

### Benefits

- Direct representation of transaction connectivity
- Natural incoming and outgoing traversals
- Bounded multi-hop investigation queries
- Support for structural network analysis
- Compatibility with centrality and community algorithms
- Clear correspondence with the Elliptic edge list

### Costs and limitations

- Path enumeration can expand rapidly with traversal depth.
- Graph algorithms may require substantial memory.
- Some aggregations may be simpler in relational SQL.
- The development subset does not represent the complete
  classification distribution.
- Unknown classification does not indicate legitimate
  or illicit activity.
- Transaction structure alone does not establish
  wallet ownership or criminal behavior.

## 5. Implementation Evidence

The development subset uses Elliptic time steps 1–10.

| Metric | Verified result |
|---|---:|
| Transaction nodes | 58,097 |
| Directed FLOW_TO relationships | 71,732 |
| Illicit transactions | 524 |
| Licit transactions | 11,944 |
| Unknown transactions | 45,629 |

The Neo4j ingestion pipeline implements:

- Source data validation
- Classification normalization
- Feature-array preparation
- Transaction uniqueness enforcement
- Parameterized batched writes
- Relationship endpoint verification
- Node and relationship count checks

The actual database was inspected and confirmed to contain
the `transaction_id_unique` uniqueness constraint and its
online supporting range index.

Previously recorded validation also confirmed 165-element
feature arrays, temporal bounds, classification totals,
and absence of unintended duplicate directed relationships.

## 6. Analytical Validation

The implemented graph supports:

- Directed two-hop transaction-chain demonstrations
- Fan-in and fan-out analysis
- Degree-distribution measurements
- Incoming, outgoing, and total degree centrality
- Leiden and Louvain community detection
- Sampled betweenness centrality

The recorded development-subset community results include:

| Algorithm | Communities |
|---|---:|
| Leiden | 198 |
| Louvain | 163 |

Their recorded Adjusted Rand Index is 0.686216.

These results establish that the chosen graph structure
supports the intended analytical workload.

They do not establish illicit behavior through community
membership or graph position alone.

## 7. Relational Comparison Validation

The same development subset was independently loaded into
PostgreSQL and Neo4j.

The validation confirmed:

- Matching transaction counts
- Matching directed relationship counts
- Identical transaction records under the validator
- Identical directed relationship sets
- Matching sampled feature vectors

A real-database benchmark smoke test validated 33 SQL/Cypher
comparison cells with no result mismatches.

The complete historical benchmark was not rerun as part
of that independent smoke test.

## 8. Decision Outcome

The decision is accepted because:

1. The model is supported by the actual source dataset.
2. The ingestion pipeline successfully populates it.
3. The graph passes documented integrity checks.
4. The required investigation queries execute against it.
5. Centrality and community analyses have been validated.
6. Equivalent relational data and selected query results
   have been independently checked.

The accepted decision applies to the validated development
scope, not an untested production-scale deployment.

## 9. Supporting Evidence

- `docs/architecture.md`
- `docs/graph-mapping.md`
- `docs/schema-design.md`
- `docs/ingestion-results.md`
- `docs/evidence/phase4-real-data-analytics.md`
- `docs/benchmark-methodology.md`
- `docs/benchmark-results.md`
- `docs/evidence/local/2026-11-22-reproducibility.md`

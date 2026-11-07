# ChainTrace — Graph Architecture

**Status:** Draft — awaiting dataset validation
**Database:** Neo4j Community Edition
**Design approach:** Query-driven graph modeling

## 1. Purpose

ChainTrace models Bitcoin transactions and their directed
relationships to support transaction tracing, structural
investigations, and graph analytics.

The design is based on the project's documented query
requirements and will be validated against the Elliptic dataset.

## 2. Proposed Graph Model

### Node: Transaction

Label: `Transaction`

Proposed properties:
- `tx_id`: unique transaction identifier
- `classification`: licit, illicit, or unknown
- `time_step`: temporal step
- `features`: transaction feature values (storage TBD)

### Relationship: FLOW_TO

Pattern:

(:Transaction)-[:FLOW_TO]->(:Transaction)

Relationship direction follows the source edge list.

No payment amount or wallet ownership information will be
assumed unless supported by the source data.

## 3. Initial Modeling Decisions

| Decision | Proposal | Rationale |
|---|---|---|
| Node model | One Transaction label | Matches transaction-level graph data |
| Relationship | Directed FLOW_TO | Supports upstream/downstream traversal |
| Classification | Node property | Simple consistent classification handling |
| Identity | Unique tx_id | Enables lookup and import validation |
| Features | Strategy pending | Depends on exploration and actual query needs |

## 4. Supported Query Patterns

- Lookup by transaction identifier
- Incoming and outgoing transaction relationships
- Bounded multi-hop tracing
- Neighbors of known illicit transactions
- Fan-in and fan-out pattern detection
- Transaction-chain investigations
- Centrality and community analysis

See `docs/requirements.md` for the full workload.

## 5. Open Design Decisions

- Verify identifier and classification formats.
- Confirm feature columns and temporal semantics.
- Decide how numeric features should be represented.
- Determine the subset-selection strategy if required.
- Select appropriate constraints and indexes.
- Define traversal depth and result limits.
- Confirm graph analytics implementation compatibility.
- Compare rejected graph-model alternatives.

## 6. Validation Dependencies

Ghizlane's dataset exploration will confirm the source
structure and data-quality characteristics.

Mohamed will review support for investigative queries
and graph analytics.

Aya will review comparability with relational SQL queries.

## 7. Status

This document is an initial architecture proposal.
No dataset-dependent design decision is final until
validated against the source data.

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

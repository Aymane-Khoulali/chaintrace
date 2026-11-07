# ChainTrace — Elliptic to Neo4j Mapping

**Status:** Proposed for team review
**Owner:** Aymane Khoulali
**Source:** Ghizlane's validated Elliptic exploration

## 1. Transaction Node

Neo4j label: `Transaction`

| Source field | Neo4j property | Type |
|---|---|---|
| txId | tx_id | Integer |
| class | classification | String |
| time_step | time_step | Integer |
| feature_1 ... feature_165 | features | Float array |

### Classification Mapping

| Source value | Neo4j value |
|---|---|
| 1 | illicit |
| 2 | licit |
| unknown | unknown |

The source labels must be retained conceptually without
treating unknown transactions as licit.

### Feature Mapping

Store the 165 anonymized numerical attributes as an
ordered numeric array named `features`.

Array position 0 corresponds to source `feature_1`.
Array position 164 corresponds to source `feature_165`.

The precise semantic meaning of individual numerical
features is not disclosed in the source dataset.

Feature values must not be interpreted as confirmed
transaction amounts, wallet addresses, or timestamps.

## 2. Relationship Mapping

Source:
elliptic_txs_edgelist.csv

Source column `txId1` maps to the starting node.
Source column `txId2` maps to the destination node.

Neo4j relationship:

(:Transaction)-[:FLOW_TO]->(:Transaction)

Direction must be preserved.

No payment amount or address ownership properties
will be invented.

## 3. Expected Full-Dataset Counts

Transactions: 203769
Directed relationships: 234355

Classification:
- illicit: 4545
- licit: 42019
- unknown: 157205

## 4. Development Subset

Initial development subset:
time steps 1 through 10.

Expected:
- 58097 transaction nodes
- 71732 directed relationships

The development subset is useful for testing but is not
representative of the full classification distribution.

The complete dataset remains the preferred reference
for final analysis if local resource testing permits.

## 5. Validation Rules

The ingestion process must verify:

- Non-null transaction IDs.
- Unique transaction IDs.
- Valid classification values.
- Time steps in the expected range.
- Exactly 165 numerical features per transaction.
- Finite numerical feature values.
- Valid directed relationship endpoints.
- No unintended duplicate relationships.
- Imported counts match the selected source records.

## 6. Query-Driven Design

The model supports:

- Fast transaction lookup by tx_id.
- Incoming and outgoing FLOW_TO traversals.
- Configurable multi-hop tracing.
- Classification-based filtering.
- Fan-in, fan-out, and chain investigations.
- Graph analytics and community detection.
- SQL-equivalent traversal comparisons.

## 7. Outstanding Review Items

- Confirm Neo4j ingestion batch strategy.
- Test feature-array storage during ingestion.
- Confirm memory requirements on student hardware.
- Review analytics compatibility with Mohamed.
- Review SQL query equivalence with Aya.

This mapping should be approved before full ingestion.

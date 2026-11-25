# ChainTrace — Preprocessing and Neo4j Ingestion Results

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Workstream:** Elliptic Dataset Preprocessing and Neo4j Ingestion
**Owner:** Ghizlane Chahid
**Independent Reviewer:** Aymane Khoulali
**Validation completed:** November 15, 2026
**Status:** Completed and independently validated for the development subset

---

## 1. Overview

This document presents the implementation, testing, and validation results of the ChainTrace data preprocessing and Neo4j ingestion pipeline.

The pipeline transforms the Elliptic Bitcoin Transaction Dataset into a directed transaction graph while preserving transaction identifiers, classification labels, temporal information, and anonymized numerical features.

The implementation includes:

- Loading and validating the three original Elliptic CSV files.
- Normalizing transaction classifications.
- Preparing ordered numerical feature arrays.
- Selecting a temporal development subset.
- Validating transaction and relationship integrity.
- Importing graph records through parameterized Neo4j batch writes.
- Enforcing transaction identifier uniqueness.
- Using `MERGE` to support repeatable ingestion without introducing duplicate records.
- Verifying database counts and stored graph properties.

The development subset covers **time steps 1–10** of the original dataset.

## 2. Source Dataset Validation

The original Elliptic dataset contains:

| Metric | Validated Result |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |
| Numerical features per transaction | 165 |
| Time steps | 49 |
| Validation status | PASSED |

Preprocessing validation checks covered transaction identifiers, classifications, time steps, numerical features, and relationship endpoints.

The source data passed the implemented structural and referential-integrity checks. The original CSV files remained unchanged.

Additional exploration findings are documented in `docs/dataset-exploration.md`.

## 3. Preprocessing and Graph Mapping

The implementation follows the ChainTrace Neo4j graph model.

### Transaction nodes

Each transaction is represented as:

```cypher
(:Transaction {
    tx_id,
    classification,
    time_step,
    features
})
```

The properties have the following meanings:

| Property | Description |
|---|---|
| `tx_id` | Original Elliptic transaction identifier |
| `classification` | Normalized transaction classification |
| `time_step` | Transaction's dataset time step |
| `features` | Ordered array of 165 numerical attributes |

### Classification normalization

| Original Value | Neo4j Value |
|---|---|
| `1` | `illicit` |
| `2` | `licit` |
| `unknown` | `unknown` |

Unknown transactions remain explicitly distinguishable from licit and illicit transactions.

### Feature ordering

The 165 anonymized numerical features are stored in their original order.

- Array index 0 corresponds to `feature_1`.
- Array index 164 corresponds to `feature_165`.

Feature values are not treated as confirmed Bitcoin amounts, wallet addresses, or timestamps because their individual semantics are anonymized.

### Directed relationships

The graph uses:

```cypher
(:Transaction)-[:FLOW_TO]->(:Transaction)
```

The original edge-list direction is preserved:

`txId1 → txId2`

For temporal subsets, only relationships whose source and destination transactions are both included are retained.

## 4. Development Subset Validation

The initial Neo4j development subset contains transactions from time steps **1–10**.

| Metric | Expected | Validated |
|---|---:|---:|
| Transaction nodes | 58,097 | 58,097 |
| Directed relationships | 71,732 | 71,732 |
| Validation status | PASS | PASS |

### Classification distribution

| Classification | Transactions |
|---|---:|
| Illicit | 524 |
| Licit | 11,944 |
| Unknown | 45,629 |
| **Total** | **58,097** |

The subset retains approximately 28.51% of the complete dataset's transactions and 30.61% of its directed relationships.

The subset does not reproduce the complete dataset's classification distribution and must not be treated as statistically representative of the full dataset.

## 5. Neo4j Ingestion Implementation

### Environment

| Component | Version or Configuration |
|---|---|
| Python | 3.12 |
| Neo4j | 2026.10.1 |
| Neo4j Python driver | 6.4.1 |
| Batch size | 1,000 |
| Development subset | Time steps 1–10 |

### Transaction uniqueness constraint

The ingestion pipeline uses the following constraint:

```cypher
CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

This prevents multiple `Transaction` nodes from sharing the same transaction identifier.

### Parameterized batch ingestion

The Python loader uses the Neo4j driver with parameterized Cypher queries.

Transaction records are ingested before relationships.

Node ingestion uses `MERGE` on `tx_id`, while relationship ingestion matches existing transaction endpoints and uses directed `MERGE` for `FLOW_TO` relationships.

The pipeline also verifies that all relationship endpoints exist before writing relationship batches.

### Ingestion execution

The development ingestion is executed from the repository root using:

```bash
python -m src.ingestion.run_ingestion
```

The initial-import runner checks for existing transaction nodes and relationships before proceeding to protect against unintended mixing with previously loaded data.

## 6. Initial Development Ingestion Results

The initial import was executed by Ghizlane Chahid against an initially empty Neo4j database.

| Metric | Expected | Actual | Status |
|---|---:|---:|---|
| Transaction nodes | 58,097 | 58,097 | PASS |
| FLOW_TO relationships | 71,732 | 71,732 | PASS |
| Transaction batches | 59 | 59 | PASS |
| Relationship batches | 72 | 72 | PASS |

**Recorded ingestion time: 18.073 seconds.**

The final database counts matched the validated source subset.

No destructive database operations were required.

## 7. Automated Testing

The completed implementation was independently tested by Aymane Khoulali.

| Test Category | Passing Tests |
|---|---:|
| Preprocessing and validation | 16 |
| Neo4j ingestion | 4 |
| **Total** | **20** |

**Result: 20 tests passed.**

The tests covered preprocessing behavior, classification mapping, transaction validation, feature ordering, relationship integrity, temporal selection, ingestion batching, and database integration behavior.

The live Neo4j integration test verified that repeated synthetic `MERGE` writes did not create additional matching nodes or relationships.

Its synthetic records were rolled back successfully.

After the rollback, the isolated test database contained:

- Transaction nodes: 0
- FLOW_TO relationships: 0

This confirmed that the integration test did not leave its synthetic graph records in the database.

## 8. Post-Ingestion Database Verification

The imported development graph was checked using read-only Cypher queries.

### Transaction classification

| Classification | Verified Count |
|---|---:|
| Illicit | 524 |
| Licit | 11,944 |
| Unknown | 45,629 |
| **Total** | **58,097** |

### Feature-array integrity

| Verification | Result |
|---|---:|
| Minimum feature-array length | 165 |
| Maximum feature-array length | 165 |
| Invalid feature arrays | 0 |

### Temporal integrity

| Verification | Result |
|---|---:|
| Minimum time step | 1 |
| Maximum time step | 10 |
| Distinct time steps | 10 |

### Duplicate verification

| Check | Result |
|---|---:|
| Duplicate transaction IDs | 0 |
| Duplicate directed FLOW_TO pairs | 0 |

The checks confirmed that the imported graph satisfied the verified structural properties of the development subset.

## 9. Independent Validation

Aymane Khoulali independently reviewed the implementation and executed the development ingestion against a separate, initially empty Neo4j database.

**Review date:** November 15, 2026

**Independent validation environment:** Isolated Neo4j container named `chaintrace-ingestion-review`.

### Independent ingestion results

| Metric | Independent Result |
|---|---:|
| Transactions imported | 58,097 |
| FLOW_TO relationships | 71,732 |
| Transaction batches | 59 |
| Relationship batches | 72 |
| Batch size | 1,000 |
| Ingestion time | 12.933 seconds |
| Runner status | PASS |

The independent review also verified classification totals, feature-array lengths, time-step boundaries, transaction identifier uniqueness, and the absence of duplicate directed relationships.

The reviewer confirmed the implementation of parameterized batching, uniqueness constraints, endpoint validation, and directed `MERGE` behavior.

### Comparison of execution times

| Execution | Ingestion Time |
|---|---:|
| Ghizlane's initial run | 18.073 seconds |
| Aymane's independent run | 12.933 seconds |

These results demonstrate successful execution in two separate environments.

They should not be interpreted as a controlled hardware-performance comparison because the two runs were conducted under different local conditions.

Full independent verification details are recorded in:

`docs/evidence/pr12-independent-validation.md`

## 10. Limitations

The following limitations must be considered when interpreting the results.

**Development subset scope:** Only time steps 1–10 were ingested and independently validated as part of this workstream. The complete 49-step dataset was validated during preprocessing, but full-dataset ingestion was not independently verified here.

**Independent batch commits:** Ingestion uses separate database transactions for individual batches. Consequently, a failure after successful earlier batches can leave a partially populated database. The complete ingestion operation is not atomic.

**Recovery requirements:** If an import fails, database state must be inspected before recovery. Destructive resets are not an appropriate default for shared environments.

**Performance scope:** The reported ingestion timings describe development-subset execution in local environments. They do not establish production-scale performance.

**Data semantics:** The 165 numerical features remain anonymized, restricting direct economic interpretation of individual feature values.

**Subset representativeness:** The temporal development subset has a different classification distribution from the complete dataset.

## 11. Reproducibility and Supporting Files

| File | Responsibility |
|---|---|
| `src/ingestion/preprocess.py` | CSV loading, classification normalization, and record preparation |
| `src/ingestion/validate.py` | Transaction and relationship validation |
| `src/ingestion/load_neo4j.py` | Parameterized Neo4j batch ingestion |
| `src/ingestion/run_ingestion.py` | Development subset ingestion runner |
| `tests/test_preprocessing.py` | Preprocessing tests |
| `tests/test_ingestion.py` | Ingestion and integration tests |
| `docs/ingestion-guide.md` | Environment setup and execution instructions |
| `docs/dataset-exploration.md` | Initial dataset exploration |
| `docs/graph-mapping.md` | Dataset-to-graph mapping |
| `docs/evidence/pr12-independent-validation.md` | Independent validation evidence |

The original Elliptic CSV files are not committed to GitHub.

## 12. Conclusion

The ChainTrace preprocessing and Neo4j batch ingestion pipeline was successfully implemented and independently validated for the Elliptic time-step 1–10 development subset.

Both the initial ingestion and independent review reproduced the expected **58,097 transaction nodes and 71,732 directed relationships**.

All 20 automated tests passed, and the independent review confirmed the verified database integrity properties.

The implementation provides a validated foundation for the project's graph analysis, relational comparison, and benchmarking work, subject to the documented dataset, performance, and recovery limitations.

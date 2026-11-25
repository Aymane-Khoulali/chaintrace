# ChainTrace — Elliptic Dataset Exploration and Preprocessing Report

**Author:** Ghizlane Chahid
**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Workstream:** Dataset Exploration, Preprocessing and Neo4j Ingestion
**Status:** Exploration completed; preprocessing and development-subset ingestion validated
**Updated:** November 25, 2026

---

## 1. Objective

This report documents the exploration, structural validation, and preprocessing decisions for the Elliptic Bitcoin Transaction Dataset used in ChainTrace.

The objectives are to:

- Understand the dataset structure and characteristics.
- Validate transaction identifiers and directed relationships.
- Identify data-quality issues.
- Examine classification distributions and temporal activity.
- Evaluate the complete dataset and a temporal development subset.
- Document the transformation of Elliptic records into the agreed Neo4j graph model.
- Summarize the dataset integrity evidence supporting ingestion and subsequent analysis.

The original source CSV files remain unchanged.

Detailed ingestion procedures and execution results are documented separately in `docs/ingestion-guide.md` and `docs/ingestion-results.md`.

## 2. Dataset Source and Data Management

**Dataset:** Elliptic Bitcoin Transaction Dataset

**Source:** https://www.kaggle.com/datasets/ellipticco/elliptic-data-set

**Research reference:** Weber et al. (2019), *Anti-Money Laundering in Bitcoin: Experimenting with Graph Convolutional Networks for Financial Forensics.*

### 2.1 Local dataset storage

The dataset is stored locally under:

`data/raw/elliptic/`

The original dataset contains three CSV files:

1. `elliptic_txs_classes.csv`
2. `elliptic_txs_edgelist.csv`
3. `elliptic_txs_features.csv`

Raw and processed dataset files are excluded from Git. The repository retains reproducible analysis code, preprocessing modules, tests, visualizations, and documentation.

### 2.2 Licensing and redistribution

The dataset is published under the Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0) license.

License: https://creativecommons.org/licenses/by-nc-nd/4.0/

ChainTrace uses the dataset for academic exploration and research. The project does not publicly redistribute modified source datasets, and the original creators are credited.

Contributors obtain the original data from the dataset source.

## 3. Dataset Overview

| Metric | Value |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |
| Numerical features per transaction | 165 |
| Temporal steps | 49 |
| Features CSV size | Approximately 658 MB |
| Optimized features DataFrame memory | 130.20 MB |

The classes file associates transaction identifiers with classification labels.

The edge-list file contains directed connections between transaction identifiers.

The features file contains transaction identifiers, time steps, and 165 anonymized numerical attributes per transaction.

Detailed field definitions are provided in `docs/data_dictionary.md`.

## 4. Classification Distribution

The original dataset contains three classification categories.

| Classification | Count | Percentage |
|---|---:|---:|
| Unknown | 157,205 | 77.15% |
| Licit | 42,019 | 20.62% |
| Illicit | 4,545 | 2.23% |
| **Total** | **203,769** | **100%** |

There are 46,564 labeled transactions.

Among labeled transactions:

- Approximately 90.24% are licit.
- Approximately 9.76% are illicit.

### Interpretation

Most transactions have an unknown classification.

Unknown transactions must not be interpreted as licit or illicit. An unknown label indicates that the dataset does not provide a confirmed classification for that transaction.

The labeled population is substantially imbalanced, with licit transactions considerably more common than illicit transactions.

This distribution must be considered when interpreting illicit transaction patterns or designing classification-based analyses.

The temporal development subset also has a different classification distribution from the complete dataset, as discussed in Section 8.

## 5. Data Quality Validation

The original CSV files were examined for structural consistency, missing records, duplicate identifiers, invalid numerical values, and relationship integrity.

### 5.1 Classification file

| Validation check | Result |
|---|---:|
| Missing transaction IDs | 0 |
| Missing classification values | 0 |
| Duplicate transaction IDs | 0 |
| Duplicate records | 0 |
| Unexpected classification labels | 0 |

**Status: PASSED**

### 5.2 Edge list

| Validation check | Result |
|---|---:|
| Missing source identifiers | 0 |
| Missing destination identifiers | 0 |
| Duplicate directed relationships | 0 |
| Self-loops | 0 |
| Invalid references to classification IDs | 0 |

**Status: PASSED**

All 203,769 transaction identifiers appear in the edge list.

The edge-list direction is preserved during preprocessing and Neo4j record preparation.

### 5.3 Features file

| Validation check | Result |
|---|---:|
| Missing values | 0 |
| Duplicate transaction identifiers | 0 |
| Duplicate complete records | 0 |
| Infinite numerical values | 0 |
| Constant numerical features | 0 |
| Missing references to classification IDs | 0 |

**Status: PASSED**

### Validation conclusion

The three source files passed the implemented structural and referential-integrity checks.

No missing-value imputation, duplicate removal, or self-loop removal was required for the validated source data.

These checks establish the verified structural properties of the dataset; they do not establish the economic meaning of individual anonymized features.

## 6. Numerical Feature Analysis

Each transaction contains 165 anonymized numerical features.

Observed numerical values range from approximately -13.09 to 289.20.

Some attributes have relatively large absolute values.

| Feature | Maximum Absolute Value |
|---|---:|
| feature_36 | 289.20 |
| feature_34 | 287.89 |
| feature_37 | 280.57 |
| feature_35 | 269.70 |
| feature_14 | 265.26 |

Large absolute values are not automatically invalid observations.

Because the individual feature semantics are anonymized, extreme values should not be removed solely based on their numerical magnitude.

### 6.1 Memory optimization

During exploration, numerical features were loaded using `float32`.

Transaction identifiers were preserved as `int64`, and time steps as `int16` in the optimized exploratory representation.

The resulting features DataFrame occupied approximately 130.20 MB.

This optimization reduced exploratory memory usage while preserving the original dataset files unchanged.

The reusable preprocessing module also enforces consistent feature ordering during Neo4j record preparation.

## 7. Temporal Analysis

The Elliptic dataset spans 49 time steps.

### 7.1 Overall transaction activity

| Metric | Result |
|---|---:|
| Average transactions per step | 4,158.55 |
| Maximum activity | 7,880 transactions, step 1 |
| Minimum activity | 1,089 transactions, step 27 |

Transaction activity varies considerably across the temporal sequence.

![Transaction activity over time](figures/transaction_activity_by_time_step.png)

### 7.2 Illicit activity

| Metric | Result |
|---|---:|
| Highest illicit transaction count | 342, step 32 |
| Highest illicit share among labeled transactions | 35.97%, step 13 |

The time step with the greatest number of illicit transactions is not the same as the time step with the highest illicit proportion among labeled transactions.

Illicit percentages are calculated using labeled transactions as the denominator.

These descriptive trends do not establish causal explanations for changes in illicit activity.

![Illicit activity over time](figures/illicit_activity_over_time.png)

## 8. Complete Dataset Versus Development Subset

A temporal development subset containing time steps 1–10 was selected for the initial Neo4j ingestion and subsequent SQL-versus-Neo4j benchmark campaign.

| Metric | Full Dataset | Development Subset |
|---|---:|---:|
| Time steps | 1–49 | 1–10 |
| Transactions | 203,769 | 58,097 |
| Directed relationships | 234,355 | 71,732 |
| Illicit transactions | 4,545 | 524 |
| Licit transactions | 42,019 | 11,944 |
| Unknown transactions | 157,205 | 45,629 |
| Illicit share among labeled | 9.76% | 4.20% |

The development subset preserves:

- 28.51% of the complete dataset's transactions.
- 30.61% of its directed relationships.

Only relationships whose source and destination transactions are both included in the selected population are retained.

### 8.1 Why use the temporal subset?

The subset provides a consistent, reproducible population for:

- Developing and testing preprocessing logic.
- Validating Neo4j graph ingestion.
- Investigating graph structure and traversal queries.
- Comparing equivalent relational and graph representations.
- Conducting the team's completed SQL-versus-Neo4j benchmark experiments.

### 8.2 Subset limitations

The development subset excludes the remaining 39 time steps.

Its classification distribution also differs from that of the complete dataset.

For example, illicit transactions account for approximately 4.20% of labeled transactions in the subset, compared with approximately 9.76% in the complete dataset.

Consequently, the subset must not be considered statistically representative of the complete Elliptic dataset.

### 8.3 Final project usage

The complete dataset was explored and structurally validated.

The time-step 1–10 development subset was used for the independently validated Neo4j ingestion and the reported PostgreSQL-versus-Neo4j benchmark campaign.

The benchmark documentation reports matching transaction and relationship sets across both databases, together with matching SQL and Cypher results for 431 tested query cases.

Feature equivalence was additionally checked on a random sample of 200 transactions.

These results support the consistency of the representations used for benchmarking, while the feature comparison does not establish exhaustive row-by-row numerical equality.

Further benchmark details are documented in `docs/benchmark-results.md`.

## 9. Implemented Preprocessing Strategy

The preprocessing strategy was implemented as reusable Python modules and validated using automated tests.

### Stage 1 — Preserve source data

The three original CSV files are kept unchanged.

Dataset dimensions and validation results are recorded to support reproducibility.

### Stage 2 — Load and validate

The pipeline loads the original CSV files and validates:

- Transaction identifier presence and uniqueness.
- Classification values.
- Time-step ranges.
- Required numerical features.
- Finite numerical values.
- Directed relationship uniqueness.
- Self-loops.
- Relationship endpoint integrity.
- Consistency between classification and feature identifiers.

Invalid records cause validation errors rather than being silently discarded.

### Stage 3 — Normalize classifications

The dataset classification values are converted as follows:

| Source value | Normalized value |
|---|---|
| `1` | `illicit` |
| `2` | `licit` |
| `unknown` | `unknown` |

Unknown classifications remain distinct.

### Stage 4 — Prepare transaction records

Each transaction is prepared with the following fields:

- `tx_id`
- `classification`
- `time_step`
- `features`

The `features` property contains an ordered array of 165 numerical values.

The implementation preserves the order of the original attributes rather than relying on arbitrary DataFrame column positions.

A regression test verifies feature ordering when input columns are rearranged.

### Stage 5 — Prepare directed relationships

The source edge list maps:

`txId1 → txId2`

to:

```cypher
(:Transaction)-[:FLOW_TO]->(:Transaction)
```

Relationship direction is preserved.

For the development subset, relationships are retained only when both endpoint transactions belong to the selected time steps.

### Stage 6 — Validate processed records

The processed development subset was independently checked against expected counts.

| Metric | Expected | Validated |
|---|---:|---:|
| Transaction nodes | 58,097 | 58,097 |
| Directed relationships | 71,732 | 71,732 |

All count checks passed.

### Stage 7 — Neo4j batch ingestion

The prepared data was imported into Neo4j using parameterized Cypher queries and configurable batching.

The implementation uses:

- A uniqueness constraint on `Transaction.tx_id`.
- `MERGE` for transaction nodes.
- Directed `MERGE` for `FLOW_TO` relationships.
- Relationship endpoint verification before relationship writes.
- Batches of 1,000 records.
- Post-ingestion count verification.

The development-subset import was completed successfully.

Implementation details and timings are documented in `docs/ingestion-results.md`.

## 10. Graph Model and Validation Results

### 10.1 Transaction graph model

The final implemented Neo4j model represents each record as a `Transaction` node:

```cypher
(:Transaction {
    tx_id,
    classification,
    time_step,
    features
})
```

The transaction identifier is an integer, classification is a normalized string, time step is an integer, and features are stored as an ordered numerical array.

Transactions are connected using directed `FLOW_TO` relationships.

No payment amounts, wallet ownership information, or timestamps were invented from the anonymized numerical attributes.

### 10.2 Initial ingestion results

| Metric | Result |
|---|---:|
| Imported Transaction nodes | 58,097 |
| Imported FLOW_TO relationships | 71,732 |
| Node batches | 59 |
| Relationship batches | 72 |
| Initial ingestion time | 18.073 seconds |

### 10.3 Independent validation

An independent review by Aymane Khoulali reproduced the expected development-subset counts.

| Metric | Independent Result |
|---|---:|
| Transaction nodes | 58,097 |
| FLOW_TO relationships | 71,732 |
| Ingestion time | 12.933 seconds |
| Automated tests | 20 passed |
| Duplicate transaction IDs | 0 |
| Duplicate directed relationships | 0 |

The independent review also confirmed the classification distribution, feature-array lengths, temporal range, and successful rollback of synthetic integration-test records.

See `docs/evidence/pr12-independent-validation.md`.

## 11. Limitations and Remaining Considerations

The completed preprocessing and ingestion work has several important limitations.

**Subset scope:** The validated Neo4j development import covers only time steps 1–10, not all 49 time steps.

**Classification imbalance:** The majority of transactions are unknown, and the subset has a different labeled-class distribution from the full dataset.

**Anonymized attributes:** Individual numerical features cannot be interpreted as verified economic quantities without additional information.

**Ingestion atomicity:** Neo4j batches commit independently. A failure partway through an import may leave a partially populated database.

**Performance generalization:** Local ingestion timings are not production-scale benchmarks.

**Full-dataset ingestion:** Full-dataset preprocessing validation was completed, but independent Neo4j ingestion of the complete dataset was outside the validated development-subset workstream.

**Benchmark scope:** The completed SQL-versus-Neo4j benchmark used the development subset. Its findings should not automatically be generalized to denser or substantially larger graphs.

## 12. Reproducibility

The following repository resources support reproduction and review.

| Resource | Location |
|---|---|
| Exploration notebook | `notebooks/01_elliptic_exploration.ipynb` |
| Data dictionary | `docs/data_dictionary.md` |
| Preprocessing module | `src/ingestion/preprocess.py` |
| Validation module | `src/ingestion/validate.py` |
| Neo4j ingestion module | `src/ingestion/load_neo4j.py` |
| Ingestion runner | `src/ingestion/run_ingestion.py` |
| Preprocessing tests | `tests/test_preprocessing.py` |
| Ingestion tests | `tests/test_ingestion.py` |
| Graph mapping | `docs/graph-mapping.md` |
| Ingestion guide | `docs/ingestion-guide.md` |
| Ingestion results | `docs/ingestion-results.md` |
| Independent review | `docs/evidence/pr12-independent-validation.md` |
| Benchmark results | `docs/benchmark-results.md` |

Exploratory visualizations:

- `docs/figures/transaction_activity_by_time_step.png`
- `docs/figures/illicit_activity_over_time.png`

The source CSV files remain excluded from the Git repository.

## 13. Conclusion

The Elliptic Bitcoin Transaction Dataset passed the implemented structural and referential-integrity validation checks.

The exploration identified substantial classification imbalance, temporal variation, and limitations associated with anonymized numerical features.

A temporal development subset containing 58,097 transactions and 71,732 directed relationships was used for validated Neo4j ingestion and the team's final reported SQL-versus-Neo4j benchmark.

The preprocessing and ingestion pipeline was independently reviewed, and all 20 automated tests passed.

These results establish a reproducible and validated data-engineering foundation for ChainTrace's graph investigations, relational comparison, and performance analysis, subject to the documented limitations.

# ChainTrace — Elliptic Dataset Exploration Report

**Author:** Ghizlane Chahid
**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Workstream:** Option A — Data Engineering & Ingestion
**Status:** Initial exploration completed; ingestion pending schema approval

## 1. Objective

This report documents the initial exploration and validation
of the Elliptic Bitcoin Transaction Dataset.

The objectives are to:

- Understand the dataset structure and characteristics.
- Validate transaction identifiers and relationships.
- Identify data quality issues.
- Analyze classification and temporal distributions.
- Evaluate full-dataset versus subset processing.
- Propose preprocessing and ingestion requirements.

The original dataset files remain unchanged.

## 2. Dataset Source

Dataset: Elliptic Bitcoin Transaction Dataset

Source:
https://www.kaggle.com/datasets/ellipticco/elliptic-data-set

Research reference:

Weber et al. (2019), "Anti-Money Laundering in Bitcoin:
Experimenting with Graph Convolutional Networks for
Financial Forensics."

### Data Management

The dataset is stored locally under:

data/raw/elliptic/

Raw and processed datasets are excluded from Git.

Only reproducible analysis code, figures, and
documentation are committed to the repository.

### Dataset Licensing and Redistribution

The Elliptic Bitcoin Transaction Dataset is published by Elliptic
under the Creative Commons Attribution-NonCommercial-NoDerivatives
4.0 International (CC BY-NC-ND 4.0) license.

Dataset source:
https://www.kaggle.com/datasets/ellipticco/elliptic-data-set

License:
https://creativecommons.org/licenses/by-nc-nd/4.0/

The license requires attribution, restricts commercial use, and
does not permit redistribution of adapted dataset material.

For ChainTrace:

- The original CSV files are downloaded and stored locally.
- Raw and processed dataset files are excluded from Git.
- Contributors download their own copies from the official source.
- Preprocessing scripts and validation procedures are documented
  to support reproducibility.
- Modified datasets will not be publicly redistributed.
- The original dataset creators will be credited in the report.

ChainTrace uses the dataset for academic research and exploration.

## 3. Dataset Overview

| Metric | Value |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |
| Numerical features | 165 |
| Time steps | 49 |
| Features CSV size | Approximately 658 MB |
| Features DataFrame memory | 130.20 MB |

The dataset contains three files:

1. elliptic_txs_classes.csv
2. elliptic_txs_edgelist.csv
3. elliptic_txs_features.csv

Detailed column definitions are provided in
docs/data_dictionary.md.

## 4. Classification Distribution

| Classification | Count | Percentage |
|---|---:|---:|
| Unknown | 157,205 | 77.15% |
| Licit | 42,019 | 20.62% |
| Illicit | 4,545 | 2.23% |

There are 46,564 labeled transactions.

Among labeled transactions:

- Approximately 90.24% are licit.
- Approximately 9.76% are illicit.

### Interpretation

The majority of transactions are unclassified.

Unknown labels must not be interpreted as licit or illicit.

The labeled subset is substantially imbalanced.

Any sampling strategy must account for this imbalance,
particularly when evaluating illicit transaction patterns.

## 5. Data Quality Validation

### 5.1 Classification File

| Check | Result |
|---|---:|
| Missing transaction IDs | 0 |
| Missing classification values | 0 |
| Duplicate transaction IDs | 0 |
| Duplicate records | 0 |
| Unexpected classification labels | 0 |

Status: PASSED

### 5.2 Edge List

| Check | Result |
|---|---:|
| Missing source IDs | 0 |
| Missing destination IDs | 0 |
| Duplicate directed edges | 0 |
| Self-loops | 0 |
| Invalid references to classification IDs | 0 |

Status: PASSED

All 203,769 transaction identifiers appear in the edge list.

### 5.3 Features File

| Check | Result |
|---|---:|
| Missing values | 0 |
| Duplicate transaction IDs | 0 |
| Duplicate complete records | 0 |
| Infinite numerical values | 0 |
| Constant numerical features | 0 |
| Missing references to classification IDs | 0 |

Status: PASSED

### Validation Conclusion

The three source files passed the initial structural
and referential-integrity checks.

No missing-value imputation, duplicate removal, or
self-loop removal is currently necessary.

These checks do not guarantee that every numerical
feature value is economically meaningful.

## 6. Numerical Feature Analysis

The features file contains 165 anonymized numerical
features per transaction.

Observed numerical values range from approximately
-13.09 to 289.20.

Some features contain relatively large absolute values.

Examples include:

| Feature | Maximum Absolute Value |
|---|---:|
| feature_36 | 289.20 |
| feature_34 | 287.89 |
| feature_37 | 280.57 |
| feature_35 | 269.70 |
| feature_14 | 265.26 |

Large absolute values are not automatically invalid.

Because individual feature semantics are anonymized,
extreme values should be investigated before filtering.

### Memory Optimization

Numerical features were loaded using float32.

Transaction IDs were preserved as int64 and time steps
as int16.

The resulting features DataFrame occupies 130.20 MB.

This optimization supports exploratory analysis without
modifying the raw dataset.

## 7. Temporal Analysis

The dataset spans 49 time steps.

### Overall Activity

| Metric | Result |
|---|---:|
| Average transactions per step | 4,158.55 |
| Maximum activity | 7,880 (step 1) |
| Minimum activity | 1,089 (step 27) |

Transaction activity fluctuates considerably over time.

### Illicit Activity

| Metric | Result |
|---|---:|
| Highest illicit count | 342 (step 32) |
| Highest illicit share among labeled | 35.97% (step 13) |

The period with the highest illicit count differs from
the period with the highest illicit proportion.

Illicit percentages are calculated among labeled
transactions only.

These observations do not establish causation.

### Visual Evidence

![Transaction activity over time](figures/transaction_activity_by_time_step.png)

![Illicit activity over time](figures/illicit_activity_over_time.png)

The illicit-activity image is the corrected version
with readable annotations.

## 8. Full Dataset vs. Temporal Subset

A candidate development subset containing time steps
1 through 10 was evaluated.

| Metric | Full Dataset | Development Subset |
|---|---:|---:|
| Transactions | 203,769 | 58,097 |
| Relationships | 234,355 | 71,732 |
| Illicit | 4,545 | 524 |
| Licit | 42,019 | 11,944 |
| Unknown | 157,205 | 45,629 |
| Illicit share among labeled | 9.76% | 4.20% |

The subset preserves:

- 28.51% of transactions.
- 30.61% of directed relationships.

All retained relationships reference selected transactions.

### Subset Limitations

The subset does not preserve the classification
distribution of the complete dataset.

It also excludes the remaining 39 time steps.

Consequently, it should not be considered representative
of the entire dataset.

### Recommendation

Use the complete dataset as the reference for final graph
analysis and benchmarking, provided resource testing confirms
that ingestion is practical.

Use the first-10-step subset for development, debugging,
and preliminary validation.

Additional subsets may be evaluated if required to
preserve different temporal periods, class distributions,
or graph structures.

The final strategy requires coordination with the
project architecture lead.

## 9. Proposed Preprocessing Strategy

### Stage 1 — Preserve Raw Data

Keep the original CSV files unchanged.

Record source filenames, dataset dimensions, and
validation results.

### Stage 2 — Load and Validate

Load the CSV files using documented data types.

Validate:

- Transaction ID uniqueness.
- Missing values.
- Allowed classification labels.
- Duplicate edges.
- Relationship endpoint integrity.
- Numerical validity.

### Stage 3 — Prepare Transaction Records

Join classification and feature information on txId.

Preserve:

- Original transaction ID.
- Time step.
- Original classification.
- Anonymized numerical feature values.

Unknown classifications must remain distinguishable.

### Stage 4 — Prepare Relationships

Preserve edge direction from txId1 to txId2.

Validate that both endpoints exist in the selected
transaction population.

For subsets, retain only edges whose endpoints
are included.

### Stage 5 — Verify Processed Data

Recheck:

- Node counts.
- Relationship counts.
- Unique identifiers.
- Classification totals.
- Referential integrity.

Document any transformations and their effects.

### Stage 6 — Prepare Neo4j Ingestion

Coordinate with Aymane to confirm:

- Transaction node label.
- Unique identifier property.
- Relationship type.
- Feature storage strategy.
- Indexes and uniqueness constraints.
- Full-dataset or subset ingestion configuration.
- Batch size and resource limits.

Do not implement full ingestion until the schema
and data strategy are approved.

## 10. Outstanding Decisions

The following items require architecture review:

1. Final Neo4j node and relationship schema.
2. Whether all 165 numerical features should be stored
   as node properties or handled separately.
3. Initial ingestion batch size.
4. Neo4j memory and disk requirements.
5. Final full-dataset versus subset strategy.
6. Benchmark dataset consistency across Neo4j
   and PostgreSQL.

## 11. Conclusion

The Elliptic dataset has passed the initial structural
and referential-integrity validation.

The exploration identified substantial classification
imbalance and temporal variation.

A complete-dataset approach is recommended for
final analysis, subject to performance and resource testing.

A smaller temporal subset can support development,
but it must not be treated as representative of
the complete dataset.

The next phase is to finalize the graph schema with
the architecture lead before implementing ingestion.

## 12. Reproducibility

Exploration notebook:

notebooks/01_elliptic_exploration.ipynb

Data dictionary:

docs/data_dictionary.md

Visualizations:

- docs/figures/transaction_activity_by_time_step.png
- docs/figures/illicit_activity_over_time.png

Environment:

- Python 3.12
- Pandas
- NumPy
- Matplotlib

All analytical findings were obtained from the
original Elliptic dataset without changing its raw files.
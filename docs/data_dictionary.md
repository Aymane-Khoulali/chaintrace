# ChainTrace — Elliptic Dataset Data Dictionary

**Author:** Ghizlane Chahid
**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Dataset:** Elliptic Bitcoin Transaction Dataset

## 1. Dataset Overview

The Elliptic dataset represents Bitcoin transactions as a
directed graph.

- Nodes represent Bitcoin transactions.
- Directed edges represent transaction relationships.
- Transaction features describe anonymized characteristics.
- Classification labels indicate licit, illicit, or unknown status.

### Dataset Dimensions

| Metric | Value |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |
| Numerical features | 165 |
| Time steps | 49 |
| Total feature-file columns | 167 |

## 2. Source Files

### 2.1 elliptic_txs_classes.csv

Contains transaction identifiers and classification labels.

| Column | Type | Description |
|---|---|---|
| txId | int64 | Unique transaction identifier |
| class | string | Transaction classification |

The file contains 203,769 records.

#### Classification Values

| Value | Meaning | Count |
|---|---|---:|
| 1 | Illicit | 4,545 |
| 2 | Licit | 42,019 |
| unknown | Unclassified | 157,205 |

Unknown does not mean licit or illicit.

The class column is loaded as a string-compatible
Pandas object because it contains mixed label values.

### 2.2 elliptic_txs_edgelist.csv

Contains directed connections between Bitcoin transactions.

| Column | Type | Description |
|---|---|---|
| txId1 | int64 | Source transaction identifier |
| txId2 | int64 | Destination transaction identifier |

The file contains 234,355 directed relationships.

Each relationship connects two transactions.

The relationship direction must be preserved when
constructing the Neo4j graph.

The exact Neo4j relationship type will be finalized
with the project architecture lead.

### 2.3 elliptic_txs_features.csv

Contains transaction identifiers, temporal information,
and anonymized numerical features.

This CSV does not contain a header row.

| Position | Notebook Name | Type | Description |
|---|---|---|---|
| 1 | txId | int64 | Transaction identifier |
| 2 | time_step | int16 | Discrete temporal period |
| 3–95 | feature_1–feature_93 | float32 | Anonymized local transaction features |
| 96–167 | feature_94–feature_165 | float32 | Anonymized aggregated neighborhood features |

The dataset contains 93 numerical local features and
72 aggregated neighborhood features, in addition
to the time-step attribute.

The original individual feature names and exact
semantic mappings are not disclosed.

Notebook names such as feature_1 are positional aliases,
not original financial attribute names.

#### Temporal Information

The time_step column contains integer values from 1 to 49.

Time steps represent ordered periods in the dataset.

They must not be interpreted as exact transaction timestamps.

#### Numerical Representation

During exploratory analysis:

- Transaction identifiers use int64.
- Time steps use int16.
- Numerical features use float32.

The resulting features DataFrame occupies approximately
130.20 MB of memory.

The original raw CSV remains unchanged.

## 3. Relationships Between Files

All three files use transaction identifiers.

- classes.txId corresponds to features.txId.
- edgelist.txId1 references features.txId.
- edgelist.txId2 references features.txId.

The same identifiers can be used to associate
classifications, features, and graph relationships.

## 4. Data Quality Summary

| Validation | Result |
|---|---|
| Missing classification values | 0 |
| Missing numerical feature values | 0 |
| Duplicate transaction identifiers | 0 |
| Duplicate directed edges | 0 |
| Self-loops | 0 |
| Invalid edge endpoints | 0 |
| Missing cross-file transaction references | 0 |
| Infinite numerical values | 0 |
| Constant numerical features | 0 |

All initial structural and referential-integrity
checks passed.

These checks do not establish that every numerical
value is economically meaningful or free of anomalies.

## 5. Proposed Neo4j Mapping

The following mapping is provisional and requires
architecture approval.

### Transaction Node

Proposed label: Transaction

Candidate properties:

- txId — unique transaction identifier
- time_step — temporal period
- class — original classification
- feature_1 through feature_165 — anonymized numerical features

### Directed Relationship

Candidate structure:

(Transaction)-[:TRANSFERS_TO]->(Transaction)

The direction follows txId1 to txId2.

The relationship name and feature-storage strategy
are subject to final schema approval.

## 6. References

- Dataset:
  https://www.kaggle.com/datasets/ellipticco/elliptic-data-set

- Weber et al., "Anti-Money Laundering in Bitcoin:
  Experimenting with Graph Convolutional Networks for
  Financial Forensics" (2019).

- ChainTrace exploration notebook:
  notebooks/01_elliptic_exploration.ipynb

# ChainTrace — Neo4j Ingestion Guide

## 1. Overview

This guide documents the ingestion of the Elliptic Bitcoin
Transaction Dataset into Neo4j.

The initial development subset contains transactions
from time steps 1–10.

The ingestion pipeline implements:

- Data loading and preprocessing
- Classification normalization
- Transaction and relationship validation
- Parameterized Neo4j batch writes
- Transaction ID uniqueness constraint
- Idempotent node and relationship MERGE operations
- Endpoint integrity verification
- Ingestion timing and count verification

## 2. Requirements

- Python 3.12
- Docker and Docker Compose
- Neo4j 2026.10.1
- Neo4j Python driver
- Original Elliptic CSV files

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 3. Dataset Structure

The original CSV files must be stored under:

```text
data/raw/elliptic/
├── elliptic_txs_classes.csv
├── elliptic_txs_features.csv
└── elliptic_txs_edgelist.csv
```

Raw dataset files must not be committed to Git.

## 4. Environment Configuration

Create a local environment file:

```bash
cp .env.example .env
```

Set a strong password in `.env`:

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_private_password
NEO4J_DATABASE=neo4j
```

Never commit `.env` or share database credentials.

## 5. Start Neo4j

From the repository root:

```bash
docker compose up -d
docker compose ps
```

Neo4j Browser is available at:

http://localhost:7474

The Python Bolt connection uses:

bolt://localhost:7687

## 6. Transaction Uniqueness Constraint

The loader creates the required constraint automatically.

Equivalent Cypher:

```cypher
CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

The constraint prevents duplicate Transaction identifiers.

## 7. Run Tests

Run the full suite:

```bash
python -m pytest tests/ -v
```

The integration test requires a running local Neo4j instance.
Synthetic test transactions are rolled back.

## 8. Initial Development Import

Run from the repository root:

```bash
python -m src.ingestion.run_ingestion
```

The script:

1. Loads all three Elliptic CSV files.
2. Normalizes classification labels.
3. Selects time steps 1–10.
4. Validates the selected data.
5. Prepares transaction and relationship records.
6. Checks that the database contains no existing
   Transaction nodes or FLOW_TO relationships.
7. Creates the uniqueness constraint.
8. Imports nodes and relationships in batches.
9. Verifies the final counts.

The batch size is 1,000.

### Expected database results

| Metric | Expected |
|---|---:|
| Transactions | 58,097 |
| Directed FLOW_TO relationships | 71,732 |
| Transaction batches | 59 |
| Relationship batches | 72 |

## 9. Verify the Imported Graph

### Node counts

```cypher
MATCH (t:Transaction)
RETURN count(t) AS total;
```

### Relationship counts

```cypher
MATCH (:Transaction)-[r:FLOW_TO]->(:Transaction)
RETURN count(r) AS total;
```

### Classification distribution

```cypher
MATCH (t:Transaction)
RETURN t.classification AS classification,
       count(t) AS transactions
ORDER BY classification;
```

Expected:

- illicit: 524
- licit: 11,944
- unknown: 45,629

### Feature lengths and time steps

```cypher
MATCH (t:Transaction)
RETURN min(size(t.features)) AS minimum_features,
       max(size(t.features)) AS maximum_features,
       min(t.time_step) AS first_time_step,
       max(t.time_step) AS last_time_step;
```

Expected:

- minimum_features: 165
- maximum_features: 165
- first_time_step: 1
- last_time_step: 10

### Duplicate directed relationships

```cypher
MATCH (a:Transaction)-[r:FLOW_TO]->(b:Transaction)
WITH a.tx_id AS source_id,
     b.tx_id AS target_id,
     count(r) AS copies
WHERE copies > 1
RETURN source_id, target_id, copies
LIMIT 10;
```

Expected: no rows returned.

## 10. Safe Reruns and Recovery

The initial import script refuses to run if the database
already contains Transaction nodes or FLOW_TO relationships.

This is a deliberate safety precaution.

The lower-level ingestion functions use MERGE, making
repeated ingestion of the same records idempotent under
the expected graph conditions.

Do not delete data or reset the database to rerun imports.

If an import fails partway through, inspect the database
counts and investigate the cause before retrying.

Do not perform destructive operations on shared databases.

## 11. Results and Evidence

The development subset was imported successfully.

- Transaction nodes: 58,097
- FLOW_TO relationships: 71,732
- Node batches: 59
- Relationship batches: 72
- Initial ingestion time: 18.073 seconds

See `docs/ingestion-results.md` for validation evidence,
test outcomes, and database verification results.

## 12. Project Files

| File | Responsibility |
|---|---|
| src/ingestion/preprocess.py | Data preparation |
| src/ingestion/validate.py | Data integrity checks |
| src/ingestion/load_neo4j.py | Neo4j batch writes |
| src/ingestion/run_ingestion.py | Development import entry point |
| tests/test_preprocessing.py | Preprocessing tests |
| tests/test_ingestion.py | Ingestion tests |
| docs/ingestion-results.md | Test and execution evidence |

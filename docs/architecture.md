# ChainTrace — Validated System Architecture

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Status:** Implemented and independently validated on the development subset
**Primary database:** Neo4j Community Edition
**Comparison database:** PostgreSQL 16
**Dataset:** Elliptic Bitcoin Transaction Dataset
**Validated subset:** Time steps 1–10
**Last reviewed:** 2026-11-22

## 1. Purpose and Scope

ChainTrace is a graph-based investigation prototype for exploring
relationships between Bitcoin transactions.

It supports transaction lookup, directed relationship tracing,
structural network analysis, graph algorithms, and comparison of
selected Cypher queries against equivalent PostgreSQL queries.

The system is intended for investigation and academic evaluation.
It is not a production cryptocurrency monitoring service.

A transaction's classification or network position must not be
interpreted as proof of criminal activity.

## 2. System Overview

The implementation has four principal layers:

1. **Dataset and preprocessing:** Python validates the original
   Elliptic CSVs and prepares database-compatible records.
2. **Graph storage:** Neo4j stores transactions and their directed
   relationships for Cypher-based investigations.
3. **Graph analytics:** Cypher and Neo4j Graph Data Science support
   structural analysis, centrality, and community detection.
4. **Relational comparison:** PostgreSQL stores the equivalent
   development dataset for SQL queries and controlled benchmarks.

Both database implementations use the same validated source subset.

The system is operated through Python scripts, database clients,
saved queries, automated tests, and reproducibility documentation.

An interactive investigation dashboard is optional and is not part
of the validated implementation described here.

## 3. Dataset

The Elliptic dataset includes:

- Transaction classification records
- Transaction feature records
- Directed transaction-to-transaction relationships

The full validated source dataset contains:

| Metric | Count |
|---|---:|
| Transactions | 203,769 |
| Directed relationships | 234,355 |

The implemented development subset selects time steps 1–10:

| Metric | Count |
|---|---:|
| Transactions | 58,097 |
| Directed relationships | 71,732 |
| Illicit transactions | 524 |
| Licit transactions | 11,944 |
| Unknown transactions | 45,629 |

The subset is practical for development and validation but does
not reproduce the full dataset's classification distribution.

All reported graph and benchmark findings must identify the
subset used.

## 4. Neo4j Property-Graph Model

### 4.1 Transaction nodes

Every source transaction is represented as:

    (:Transaction)

Properties:

| Property | Representation | Purpose |
|---|---|---|
| `tx_id` | Integer | Unique transaction identifier |
| `classification` | String | Illicit, licit, or unknown |
| `time_step` | Integer | Ordered dataset period |
| `features` | Numeric array | 165 anonymized source features |

Classification normalization:

- Source `1` becomes `illicit`.
- Source `2` becomes `licit`.
- Source `unknown` remains `unknown`.

The `features` array preserves source feature ordering.
Array positions 0–164 correspond to features 1–165.

Individual anonymized features are not assumed to represent
payment amounts, wallet addresses, or real-world identities.

The `time_step` property represents a dataset period, not an
exact transaction timestamp.

### 4.2 Directed relationships

Source edges are represented as:

    (:Transaction)-[:FLOW_TO]->(:Transaction)

The direction follows the source edge list:

    txId1 -> txId2

This direction supports separate upstream and downstream tracing.

`FLOW_TO` represents the dataset's directed transaction
relationship. It is not proof of a direct payment between
identified wallets or individuals.

### 4.3 Transaction uniqueness

The implemented Neo4j constraint is:

```cypher
CREATE CONSTRAINT transaction_id_unique IF NOT EXISTS
FOR (t:Transaction)
REQUIRE t.tx_id IS UNIQUE;
```

Neo4j maintains a supporting range index for the unique
transaction identifier.

The active local database was verified to contain this constraint
and its online supporting index.

Additional classification and time-step indexes were considered
during design, but were not present in the verified local schema.

No measured performance improvement should be attributed to
indexes that were not actually installed and tested.

## 5. Preprocessing and Ingestion Architecture

The Python ingestion implementation is organized into:

- `src/ingestion/preprocess.py`
- `src/ingestion/validate.py`
- `src/ingestion/load_neo4j.py`
- `src/ingestion/run_ingestion.py`

The pipeline:

1. Loads the original Elliptic CSV files.
2. Normalizes classification values.
3. Selects the configured development subset.
4. Validates transaction identifiers and features.
5. Validates directed relationship endpoints.
6. Prepares database-compatible records.
7. Creates the transaction uniqueness constraint.
8. Ingests transaction nodes in parameterized batches.
9. Verifies relationship endpoints.
10. Ingests directed relationships in parameterized batches.
11. Verifies resulting database counts.

The Neo4j writer uses `MERGE` to avoid creating duplicate
transaction nodes or duplicate directed relationships.

The development-subset runner refuses initial ingestion when
Transaction/FLOW_TO records already exist. It should therefore
not be treated as an unrestricted rerunnable loading command.

The local reproduced Neo4j ingestion completed in 13.024 seconds
with 59 transaction batches and 72 relationship batches.

See `docs/ingestion-guide.md` and
`docs/evidence/local/2026-11-22-reproducibility.md`.

## 6. Query Architecture

ChainTrace uses Cypher for transaction-level investigations.

Supported query patterns include:

- Transaction lookup by identifier
- Incoming and outgoing relationship exploration
- Bounded multi-hop tracing
- Fan-in and fan-out analysis
- Degree-distribution analysis
- Directed transaction-chain investigations

Queries are stored under `queries/cypher/`.

Bounded traversal is important because unrestricted path
enumeration can generate large intermediate results.

The graph model is query-driven: transaction connectivity is
represented directly rather than reconstructed through
relational joins.

## 7. Graph Analytics

ChainTrace uses Cypher and Neo4j Graph Data Science for network
analysis.

The validated analytical work includes:

### 7.1 Degree and structural analysis

- Fan-in and fan-out rankings
- Degree distributions
- Incoming, outgoing, and total degree centrality

### 7.2 Community detection

- Leiden community detection
- Louvain community detection
- Community-size comparison
- Membership comparison using Adjusted Rand Index

The recorded development-subset results include:

| Metric | Result |
|---|---:|
| Leiden communities | 198 |
| Louvain communities | 163 |
| Leiden–Louvain ARI | 0.686216 |

These are algorithm-dependent partitions, not verified
real-world criminal organizations.

### 7.3 Betweenness centrality

Sampled betweenness centrality was executed using:

- Sampling size: 100
- Sampling seed: 42
- Concurrency: 1

The reported scores are approximate sampled estimates,
not exact all-source betweenness values.

Analytics validation was performed using dedicated Neo4j
environments with compatible Graph Data Science support.

See `docs/evidence/phase4-real-data-analytics.md`.

## 8. PostgreSQL Comparison Architecture

PostgreSQL serves as the relational comparison baseline.

The SQL implementation uses transaction and relationship
records derived from the same source dataset.

Related implementation files include:

- `src/sql_comparison/load_postgres.py`
- `src/sql_comparison/benchmark.py`
- `src/sql_comparison/plot_benchmark.py`

The comparison evaluates selected operations implemented
using both Cypher and SQL.

The evaluation includes:

- Data-equivalence checks
- Query-result equivalence
- Repeated latency measurements
- Execution-plan evidence
- Indexing experiments
- Historical benchmark artifacts

The relational baseline must not be assumed to be universally
slower or faster than Neo4j.

Performance depends on the query, indexes, execution strategy,
dataset, hardware, and measurement methodology.

## 9. Cross-Database Validation

On 2026-11-22, the local Neo4j and PostgreSQL instances were
independently checked for equivalence.

Results:

| Check | Result |
|---|---|
| Transaction count | 58,097 in each database |
| Relationship count | 71,732 in each database |
| Transaction records | Identical under the validator |
| Directed relationship sets | Identical |
| Deterministic feature sample | 200 matched |

The feature comparison was sampled rather than exhaustive.

A corrected real-database benchmark smoke test additionally
validated 33 SQL/Cypher comparison cells with 198 measured
executions and no detected result mismatches.

This smoke test was not a full reproduction of the historical
benchmark experiment.

See:

- `docs/benchmark-methodology.md`
- `docs/benchmark-results.md`
- `docs/evidence/local/2026-11-22-reproducibility.md`

## 10. Local Deployment

The project uses Docker Compose with two principal services.

### Neo4j

- Image: `neo4j:2026.10.1`
- Browser endpoint: `127.0.0.1:7474`
- Bolt endpoint: `127.0.0.1:7687`
- Persistent data and log volumes
- Graph Data Science configured through `NEO4J_PLUGINS`

The Compose configuration declares the plugin; actual runtime
availability must be verified when preparing a fresh environment.

### PostgreSQL

- Image: `postgres:16`
- Host port: `${PG_PORT:-5432}`
- Persistent data volume
- Resource and memory settings defined in Docker Compose

Database passwords come from local environment configuration
and are not committed to Git.

The ports are bound to the loopback interface.

The deployed configuration is a local development architecture.
It does not implement a distributed database cluster.

## 11. Data Integrity and Operational Boundaries

The implementation prioritizes:

- Transaction identity validation
- Referential integrity checks during ingestion
- Directed relationship preservation
- Controlled traversal depth
- Reproducibility and deterministic comparisons
- Automated tests and version-controlled evidence

The active local Neo4j database also contains unrelated
Facility-labeled nodes from an earlier exercise.

These nodes were preserved during local ChainTrace ingestion,
but they are not part of the ChainTrace domain model.

ChainTrace's verified transaction and relationship counts refer
only to its `Transaction` and `FLOW_TO` records.

## 12. Architecture Decisions and Limitations

The selected transaction-centric graph model directly reflects
the structure of the Elliptic dataset.

Address-centric alternatives were not implemented because the
required wallet/address ownership information is not available
from the validated source records.

The PostgreSQL implementation is maintained as a genuine
comparison baseline rather than dismissed by assumption.

Key limitations:

- Analysis uses only Elliptic time steps 1–10.
- Unknown classification is not equivalent to licit or illicit.
- Graph connectivity alone does not prove criminal activity.
- The 165 anonymized features have restricted interpretability.
- Sampled betweenness is not exact betweenness.
- Algorithm results may depend on configuration and sampling.
- Local benchmark findings do not establish production performance.
- No distributed deployment or replication was implemented.
- No validated interactive dashboard is included.

## 13. Supporting Documents

- `docs/requirements.md`
- `docs/graph-mapping.md`
- `docs/schema-design.md`
- `docs/decisions/001-transaction-graph-model.md`
- `docs/ingestion-guide.md`
- `docs/evidence/phase4-real-data-analytics.md`
- `docs/benchmark-methodology.md`
- `docs/benchmark-results.md`
- `docs/evidence/local/2026-11-22-reproducibility.md`

Distribution, replication, consistency, and CAP-related design
trade-offs will be documented separately as part of the final
academic deliverables.

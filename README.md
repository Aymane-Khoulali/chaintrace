# ChainTrace

### Bitcoin Transaction Graph: Tracing Illicit Funds

**A graph-based Bitcoin transaction investigation and database comparison project.**

ChainTrace investigates directed transaction relationships in the
Elliptic Bitcoin Transaction Dataset using Neo4j, Cypher, Python,
and graph analytics.

It also implements a PostgreSQL representation of the same validated
data to compare relational SQL with graph-oriented queries.

The project focuses on reproducible ingestion, transaction tracing,
structural analysis, community detection, and controlled
SQL/Cypher comparisons.

**Project status:** Implemented academic prototype;
final technical report and presentation in progress.

**University:** Université Internationale de Rabat (UIR)
**Program:** Computer Engineering — Big Data & Artificial Intelligence
**Module:** NoSQL Databases
**Academic year:** 2026–2027

---

## 1. Project Overview

Bitcoin transaction networks contain relationships that can be
investigated as directed graphs.

ChainTrace represents transactions as graph nodes and observed
transaction-flow relationships as directed edges.

This enables investigation of local neighborhoods, multi-hop
connections, transaction activity, structural importance, and
community organization.

The project addresses four main questions:

1. How can the Elliptic dataset be modeled and validated as a
   transaction graph?
2. Which structural patterns can be investigated using Cypher
   and graph algorithms?
3. How do equivalent Neo4j and PostgreSQL queries compare
   on the validated development subset?
4. What architectural limitations and scalability considerations
   arise from the chosen database design?

**Important:** A transaction's connectivity or centrality does
not by itself establish illicit activity.

The dataset is anonymized, and reported results must be
interpreted within its labeling and coverage limitations.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Primary database | Neo4j 2026.10.1 |
| Graph query language | Cypher |
| Graph algorithms | Neo4j Graph Data Science |
| Relational comparison | PostgreSQL 16 |
| Relational query language | SQL, including recursive CTEs |
| Data processing | Pandas, NumPy |
| Visualization | Matplotlib |
| Database connectivity | Neo4j Python driver, psycopg 3 |
| Deployment | Docker Compose |
| Testing | pytest |
| Technical report | LaTeX |

The implemented prototype uses standalone database instances.
It does not currently provide a distributed database cluster
or a Streamlit dashboard.

---

## 3. System Architecture

The application consists of five logical stages:

```text
       Elliptic Bitcoin Transaction Dataset
                      |
                      v
          Python Data Preprocessing
          - Classification mapping
          - Feature preparation
          - Integrity validation
                      |
              +-------+-------+
              |               |
              v               v
            Neo4j         PostgreSQL
         Graph model    Relational model
              |               |
              v               v
         Cypher / GDS    SQL / Recursive CTEs
              |               |
              +-------+-------+
                      |
                      v
          Result Equivalence Checks
          Performance Benchmarking
          Technical Documentation
```

Neo4j is the primary graph investigation environment.

PostgreSQL provides an independently loaded relational
representation for comparison.

These systems are not automatically synchronized replicas.

For further details, see
[Architecture](docs/architecture.md),
[Schema Design](docs/schema-design.md),
and [Graph Model ADR](docs/decisions/001-transaction-graph-model.md).

---

## 4. Dataset

ChainTrace uses the
[Elliptic Bitcoin Transaction Dataset](https://www.kaggle.com/datasets/ellipticco/elliptic-data-set).

The source files describe transactions, their features,
classification labels, and directed relationships.

### Dataset scope

| Metric | Full source dataset | Validated development subset |
|---|---:|---:|
| Transactions | 203,769 | 58,097 |
| Directed relationships | 234,355 | 71,732 |
| Time steps | 1–49 | 1–10 |
| Numerical features per transaction | 165 | 165 |

### Development subset classifications

| Classification | Transactions |
|---|---:|
| Licit | 11,944 |
| Illicit | 524 |
| Unknown | 45,629 |
| **Total** | **58,097** |

The development subset is used for reproducible ingestion,
graph investigations, and the validated SQL/Cypher comparisons.

The complete source dataset is larger than the subset
used in the reported local validation.

### Required raw files

Place the original dataset files in:

```text
data/raw/elliptic/
├── elliptic_txs_classes.csv
├── elliptic_txs_features.csv
└── elliptic_txs_edgelist.csv
```

The raw dataset is not distributed through this repository.

See [Dataset Exploration](docs/dataset-exploration.md)
and [Data Dictionary](docs/data_dictionary.md).

---

## 5. Implemented Capabilities

### Data preprocessing and validation

- Load Elliptic transaction, feature, and relationship files.
- Normalize transaction classifications.
- Select the development time-step range.
- Validate transaction identifiers and edge endpoints.
- Preserve the expected 165-feature ordering.
- Check ingestion results against expected counts.

### Neo4j graph storage

- Create `Transaction` nodes.
- Create directed `FLOW_TO` relationships.
- Enforce transaction identifier uniqueness.
- Perform parameterized batch ingestion.
- Validate node counts, edge counts, and classifications.

### Graph investigations and analytics

- Inspect transaction neighborhoods.
- Explore bounded directed transaction paths.
- Investigate fan-in and fan-out patterns.
- Analyze transaction degree and structural importance.
- Perform community detection using Leiden and Louvain.
- Evaluate sampled betweenness centrality.

Graph findings are interpreted as structural observations,
not automatic evidence of criminal behavior.

### PostgreSQL comparison

- Load the same validated development subset.
- Represent transactions and relationships relationally.
- Execute SQL equivalents of selected Cypher queries.
- Compare normalized results for correctness.
- Measure query performance under documented conditions.

### Benchmarking and evidence

The repository includes benchmark code, comparison
documentation, validation evidence, and generated figures.

The original benchmark reported matching SQL/Cypher
results across 431 of 431 comparison cells.

A separate local validation campaign checked 33
comparison cells across 198 measured executions,
with zero detected mismatches.

These are distinct validation campaigns.

Results apply to the measured workload and environment;
they are not universal database performance rankings.

---

## 6. Quick Start

### Requirements

- Python 3.12
- Docker and Docker Compose
- Git
- Original Elliptic CSV files
- Sufficient system resources for both databases

### Clone the repository

```bash
git clone https://github.com/Aymane-Khoulali/chaintrace.git
cd chaintrace
```

### Create a Python environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate the virtual environment
using the appropriate PowerShell or Command Prompt command.

### Configure environment variables

```bash
cp .env.example .env
```

Configure the following variables using local values:

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_private_password
NEO4J_DATABASE=neo4j

PG_HOST=localhost
PG_PORT=5432
PG_DB=chaintrace
PG_USER=chaintrace
PG_PASSWORD=your_private_password
```

Ensure the credentials are consistent with the
Docker Compose database configuration.

Never commit `.env` or share real credentials.

### Start database services

```bash
docker compose up -d
docker compose ps
```

The Compose configuration defines:

- `neo4j`
- `postgres`

Neo4j Browser is normally available at:

http://localhost:7474

See [Neo4j Ingestion Guide](docs/ingestion-guide.md)
and [PostgreSQL Setup](docs/postgres-setup.md).

---

## 7. Load the Development Dataset

Ensure the three Elliptic CSV files are present under
`data/raw/elliptic/` before running ingestion.

### Neo4j

```bash
python -m src.ingestion.run_ingestion
```

The development import targets time steps 1–10.

**Safety:** The initial Neo4j import command refuses to
proceed when the target database already contains
`Transaction` nodes or `FLOW_TO` relationships.

Do not delete existing database data just to rerun it.

### PostgreSQL

```bash
python -m src.sql_comparison.load_postgres
```

The PostgreSQL loader uses the same development subset
and shared preprocessing logic.

It also supports an explicit `--replace` option.
That option modifies existing relational data and
should only be used when an intentional reload is needed.

See [PostgreSQL Setup](docs/postgres-setup.md)
for details.

### Verify the Neo4j graph

Run these queries in Neo4j Browser:

```cypher
MATCH (t:Transaction)
RETURN count(t) AS transactions;
```

Expected development-subset count: `58097`.

```cypher
MATCH (:Transaction)-[r:FLOW_TO]->(:Transaction)
RETURN count(r) AS relationships;
```

Expected development-subset count: `71732`.

```cypher
MATCH (t:Transaction)
RETURN t.classification AS classification,
       count(t) AS transactions
ORDER BY classification;
```

Expected labels: `licit`, `illicit`, and `unknown`.

---

## 8. SQL/Cypher Comparison

The comparison pipeline is implemented under:

```text
src/sql_comparison/
sql_comparison/
benchmarks/
```

The benchmark entry point supports configurable
traversal depth, repetitions, warm-up executions,
seed counts, and hub counts.

View its arguments with:

```bash
python -m src.sql_comparison.benchmark --help
```

Read the methodology before executing a benchmark
against populated databases.

See:

- [SQL Comparison Plan](docs/sql-comparison-plan.md)
- [Benchmark Methodology](docs/benchmark-methodology.md)
- [Benchmark Results](docs/benchmark-results.md)

The benchmark design and the measurements actually
completed are not interchangeable. Consult the
results and evidence files for validated claims.

---

## 9. Selected Results

### Data integrity

For the validated development subset:

- 58,097 transaction nodes.
- 71,732 directed relationships.
- 165 numerical features per transaction.
- 524 illicit transactions.
- 11,944 licit transactions.
- 45,629 unknown transactions.

Independent comparison checks established equivalence
between the Neo4j and PostgreSQL representations
for the validated transaction and relationship sets.

### Graph analytics

The recorded community-detection analysis produced:

- 198 Leiden communities.
- 163 Louvain communities.
- Adjusted Rand Index: approximately 0.686.

These results describe the evaluated graph and
algorithm settings; community membership does not
imply illicit classification.

### Query validation

Two recorded validation campaigns provide evidence:

- Original benchmark: 431/431 SQL/Cypher result-equivalence
  checks passed.
- Independent local validation: 33 comparison cells,
  198 measured executions, and zero detected mismatches.

These results were obtained in separate runs and should
not be combined into a single benchmark total.

Benchmark latency comparisons require the
corresponding workload, hardware, and configuration
context before drawing conclusions.

### Figures

Benchmark and analysis figures are available in
[`docs/figures/`](docs/figures/).

Detailed evidence is recorded in
[`docs/evidence/`](docs/evidence/)
and the accompanying results documents.

---

## 10. Testing

Run the automated Python test suite:

```bash
python -m pytest tests/ -v
```

Some integration tests require running database services.

The test suite covers relevant preprocessing,
ingestion, validation, and comparison behavior.

For historical execution evidence, consult
the test and validation documentation.

---

## 11. Repository Structure

```text
chaintrace/
├── benchmarks/          # Benchmark configuration and results
├── data/                # Dataset directories and local raw data
├── docs/                # Architecture, experiments, evidence, figures
├── notebooks/           # Exploratory analysis notebooks
├── presentation/        # Presentation materials
├── queries/             # Query resources
├── report/              # Modular LaTeX technical report
│   ├── chapters/
│   ├── figures/
│   ├── main.tex
│   └── references.bib
├── scripts/             # Supporting validation utilities
├── sql_comparison/      # Relational schema and query resources
├── src/
│   ├── ingestion/
│   └── sql_comparison/
├── tests/               # Automated tests
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## 12. Documentation

| Document | Description |
|---|---|
| [Requirements](docs/requirements.md) | Functional and nonfunctional requirements |
| [Architecture](docs/architecture.md) | System components and design |
| [Schema Design](docs/schema-design.md) | Graph and relational representation |
| [Data Dictionary](docs/data_dictionary.md) | Dataset attributes and interpretation |
| [Ingestion Guide](docs/ingestion-guide.md) | Neo4j data loading |
| [Ingestion Results](docs/ingestion-results.md) | Import validation |
| [Graph Analysis Plan](docs/graph-analysis-plan.md) | Investigation and analytics approach |
| [Cypher Query Design](docs/cypher-query-design.md) | Graph query rationale |
| [PostgreSQL Setup](docs/postgres-setup.md) | Relational database configuration |
| [Benchmark Results](docs/benchmark-results.md) | Recorded performance experiments |
| [Distribution and Consistency](docs/distribution-consistency.md) | Distributed-systems trade-offs |
| [Final Report](report/main.tex) | LaTeX report entry point |

The report foundation includes completed coordinator-owned
chapters and placeholders for remaining team contributions.
It is not yet the finalized submission report.

---

## 13. Team

ChainTrace is developed at the
Université Internationale de Rabat.

| Member | Primary responsibility |
|---|---|
| Aymane Khoulali | Coordination, architecture, integration, technical report |
| Ghizlane Chahid | Dataset exploration, preprocessing, Neo4j ingestion |
| Mohamed Raiss | Cypher investigations and graph analytics |
| Aya Cheqri | PostgreSQL implementation, SQL comparison and benchmarks |

**Module instructor:** Professor Anas Knari

---

## 14. Limitations and Future Work

The current implementation is an academic research prototype.

Important limitations include:

- Evaluation centered on a temporal development subset.
- Anonymized transactions and incomplete classification coverage.
- Benchmark conclusions restricted to tested workloads.
- Standalone database deployment rather than a replicated cluster.
- No implemented web investigation dashboard.
- Structural graph measures are not direct evidence of illicit activity.

Potential extensions include broader dataset evaluation,
additional investigation workflows, improved visualization,
and carefully evaluated scalability strategies.

Such extensions are future work, not currently verified features.

---

## 15. Academic Context

This repository is an educational project investigating
graph database modeling, transaction-network analysis,
and relational-versus-graph query execution.

It is not a financial compliance product,
a production forensic platform, or a system that
establishes criminal activity from graph structure alone.

The Elliptic dataset remains subject to its
original licensing and attribution requirements.

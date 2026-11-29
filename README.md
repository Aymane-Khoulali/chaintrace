# ChainTrace

![ChainTrace, tracing illicit funds across Bitcoin transactions. Gold Bitcoin coin and a highlighted path through a directed transaction graph, with the UIR College of Engineering & Architecture and ESIN logos.](docs/assets/chaintrace-hero.png)

**Bitcoin transaction tracing with Neo4j and PostgreSQL**<br>
Aymane Khoulali · Ghizlane Chahid · Mohamed Raiss · Aya Cheqri<br>
Supervised by **Professor Anas Knari** · Université Internationale de Rabat · NoSQL Databases · 2026–2027

ChainTrace turns the Elliptic Bitcoin dataset into a directed graph you can explore in Neo4j. Follow transactions across multiple hops, find where flows converge or branch, and see how equivalent queries behave on the same data in PostgreSQL.

**[Final report (PDF)](report/Final%20Report/ChainTrace%20Report.pdf)** · **[Defense slides (PowerPoint)](presentation/ChainTrace%20Presentation.pptx)**

[Live demo runbook](docs/ChainTrace_Live_Demo_Runbook.md) · [Quick start](#quick-start) · [Benchmark results](#neo4j-vs-postgresql) · [Technical report sources](report/main.tex)

## What ChainTrace shows

| Validated Elliptic subset | Result |
| --- | ---: |
| Bitcoin transactions | 58,097 |
| Directed relationships | 71,732 |
| Time steps | 1–10 |
| Dataset classifications | 11,944 licit · 524 illicit · 45,629 unknown |
| Original SQL/Cypher result checks | 431 / 431 matched |

Each transaction becomes a `Transaction` node and each observed connection becomes a directed `FLOW_TO` relationship. Python prepares and validates the CSV data before loading it into Neo4j and PostgreSQL. The Neo4j queries cover bounded paths, fan-in, fan-out, and centrality. The Graph Data Science examples explore how Leiden and Louvain group the same network. A path or a high-degree node can guide an investigation. The dataset’s labels and the graph’s connections alone cannot establish criminal activity.

[Architecture](docs/architecture.md) · [Cypher queries](queries/cypher/README.md) · [Graph analytics evidence](docs/evidence/phase4-real-data-analytics.md) · [Data dictionary](docs/data_dictionary.md)

## Quick start

Use **Python 3.12**, **Docker with Compose**, and the [Elliptic Bitcoin dataset](https://www.kaggle.com/datasets/ellipticco/elliptic-data-set). The Compose file runs Neo4j with Graph Data Science and PostgreSQL 16 on local ports.

```bash
git clone https://github.com/Aymane-Khoulali/chaintrace.git
cd chaintrace
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `NEO4J_PASSWORD` and `PG_PASSWORD` in your local `.env`. Put these three original files under `data/raw/elliptic/`:

```text
elliptic_txs_classes.csv
elliptic_txs_features.csv
elliptic_txs_edgelist.csv
```

Start both services, then load the development subset once the services are ready:

```bash
docker compose up -d
docker compose ps
python -m src.ingestion.run_ingestion
python -m src.sql_comparison.load_postgres
```

Use the loaders on a fresh database setup. See the [Neo4j ingestion guide](docs/ingestion-guide.md) and [PostgreSQL setup](docs/postgres-setup.md) for verification and rerun behavior.

## Trace your first Bitcoin path

Open Neo4j Browser at <http://localhost:7474>, sign in as `neo4j` with the password from `.env`, and run:

```cypher
MATCH p = (a:Transaction {tx_id: 34507328})
  -[:FLOW_TO]->(b:Transaction {tx_id: 16134})
  -[:FLOW_TO]->(c:Transaction {tx_id: 43478842})
RETURN p;
```

The result is the two-hop path `34507328 → 16134 → 43478842`. The [three- to four-minute demo runbook](docs/ChainTrace_Live_Demo_Runbook.md) adds graph counts, fan-in and fan-out, and a query plan showing how Neo4j finds the starting transaction.

## Neo4j vs. PostgreSQL

Both systems were queried on Elliptic time steps 1–10. In the original warm-cache benchmark, PostgreSQL had lower client latency for this workload. Neo4j expressed bounded paths directly in Cypher, and its reported server timing stayed between 1 and 2 ms in the selected downstream tracing series.

| Downstream path query | PostgreSQL client | Neo4j client | Neo4j reported server |
| --- | ---: | ---: | ---: |
| 1 hop | 0.78 ms | 3.20 ms | 1.0 ms |
| 3 hops | 1.80 ms | 9.53 ms | 1.0 ms |
| 6 hops | 3.17 ms | 14.38 ms | 2.0 ms |

The table shows warm-cache medians for the five deepest seeds in workload Q06. Client timings include data transfer and decoding. A separate local smoke test checked 33 comparison cells over 198 measured executions and found zero result mismatches. The timings describe the tested machine, seed selection, and database configuration.

[Benchmark methodology](docs/benchmark-methodology.md) · [Results and figures](docs/benchmark-results.md) · [Raw benchmark artifacts](benchmarks/results/) · [Independent validation](docs/evidence/local/2026-11-22-reproducibility.md)

## Reproduce and explore

```bash
python -m pytest -q -m 'not integration'
python -m src.sql_comparison.benchmark --help
```

Run `python -m pytest -q` with Neo4j available and the connection configured for the integration tests. The [benchmark methodology](docs/benchmark-methodology.md) documents how to run comparisons on populated databases.

| Path | What’s inside |
| --- | --- |
| [`src/ingestion/`](src/ingestion/) · [`data/`](data/) | Shared data preparation, graph loading, and integrity checks |
| [`queries/cypher/`](queries/cypher/) | Directed paths, graph patterns, centrality, and community detection |
| [`sql_comparison/`](sql_comparison/) · [`src/sql_comparison/`](src/sql_comparison/) | Relational schema, loader, equivalence checks, and benchmark runner |
| [`notebooks/`](notebooks/) · [`docs/evidence/`](docs/evidence/) | Dataset exploration and recorded validation |
| [`report/main.tex`](report/main.tex) · [`presentation/outline.md`](presentation/outline.md) | Ten-chapter LaTeX report and presentation outline |

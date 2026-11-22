# ChainTrace — Final Technical Report Outline

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds
**Institution:** Université Internationale de Rabat
**Status:** Structure approved for drafting; contributions pending

## Front Matter

- Title page
- Project team and affiliations
- Abstract and keywords
- Table of contents
- List of figures and tables, if appropriate

## 1. Introduction

**Owner:** Aymane

- Cryptocurrency transaction investigation context
- Problem statement and research motivation
- Project objectives
- Scope and research questions
- Report organization

**Evidence:** docs/requirements.md

## 2. Technical Background

**Owner:** Aymane

- Bitcoin transaction graph concepts
- Property graph databases and Cypher
- Relational databases and recursive SQL
- Centrality and community detection
- Related work and source references

## 3. Requirements and System Architecture

**Owner:** Aymane

- Functional and non-functional requirements
- Validated local system architecture
- Neo4j and PostgreSQL responsibilities
- Architecture diagram
- Transaction-centric modeling decision
- Technology stack

**Evidence:**
- docs/requirements.md
- docs/architecture.md
- docs/decisions/001-transaction-graph-model.md

## 4. Dataset and Preprocessing

**Owner:** Ghizlane

- Elliptic dataset origin and composition
- Full dataset characteristics
- Development subset selection
- Classification and feature mapping
- Data-quality and integrity checks
- Preprocessing workflow

**Evidence:**
- docs/dataset-exploration.md
- docs/data_dictionary.md
- docs/graph-mapping.md

## 5. Neo4j Graph Modeling and Ingestion

**Owners:** Ghizlane and Aymane

- Property graph schema
- Transaction properties and FLOW_TO direction
- Constraints and indexing
- Batch ingestion process
- Ingestion verification
- Reproducibility

**Evidence:**
- docs/schema-design.md
- docs/ingestion-guide.md
- docs/ingestion-results.md
- docs/evidence/local/2026-11-22-reproducibility.md

## 6. Graph Investigations and Analytics

**Owner:** Mohamed

- Transaction lookup and multi-hop tracing
- Upstream and downstream investigations
- Fan-in and fan-out analysis
- Degree centrality
- Sampled betweenness centrality
- Leiden and Louvain community detection
- Results, interpretations, and limitations

**Evidence:**
- docs/cypher-query-design.md
- docs/graph-analysis-plan.md
- docs/evidence/phase4-real-data-analytics.md

## 7. PostgreSQL and SQL Comparison

**Owner:** Aya

- Relational schema and ingestion
- SQL query equivalents
- Correctness and semantic equivalence
- Recursive SQL versus Cypher
- Query plans and indexing

**Evidence:**
- docs/sql-comparison-plan.md
- docs/postgres-setup.md
- docs/benchmark-methodology.md

## 8. Benchmark Methodology and Results

**Owner:** Aya

- Benchmark questions and hypotheses
- Hardware and software environment
- Workloads and parameter selection
- Warm-ups, repetitions, and timing
- Query-result equivalence
- SQL/Cypher performance results
- Indexing experiment
- Statistical interpretation and limitations
- Independent reproducibility smoke test

**Evidence:**
- docs/benchmark-methodology.md
- docs/benchmark-results.md
- benchmarks/results/
- docs/evidence/local/2026-11-22-reproducibility.md

Do not represent the independent 33-cell smoke test
as a full rerun of the historical benchmark.

## 9. Distribution and Consistency

**Owner:** Aymane

- Current standalone deployment
- Replication and fault tolerance
- Database and cross-system consistency
- CAP theorem and partition trade-offs
- Graph partitioning challenges
- Future scaling considerations

**Evidence:** docs/distribution-consistency.md

## 10. Discussion, Limitations, and Conclusion

**Owner:** Aymane; reviewed by all

- Main technical findings
- Neo4j and PostgreSQL trade-offs
- Reproducibility and validation
- Dataset and algorithm limitations
- Future improvements
- Final conclusions

## Back Matter

- Bibliography
- Team contributions
- Relevant query examples
- Supplementary experiment details
- Reproduction instructions

## Editorial Rules

1. All reported measurements must originate from saved evidence.
2. Distinguish full-dataset validation from development-subset experiments.
3. Do not infer criminal behavior from graph metrics alone.
4. Do not claim distributed deployment or unsupported features.
5. Do not claim the full historical benchmark was independently rerun.
6. Preserve figures, sources, and experiment provenance.
7. Integrate teammate contributions without replacing their evidence.
8. Use consistent terminology, citations, and figure numbering.

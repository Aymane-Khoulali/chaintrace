# ChainTrace — Final Oral Presentation Plan

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds  
**University:** Université Internationale de Rabat (UIR)  
**Module:** NoSQL Databases  
**Instructor:** Professor Anas Knari  
**Academic year:** 2026–2027

## Presentation approach

- Proposed length: 10 slides.
- Audience: module instructor and academic evaluators.
- Goal: explain the implementation, demonstrate technical
  understanding, and defend the experimental findings.
- Use the UIR and TICLab logos on the title slide.
- Prefer diagrams, graph queries, and actual results over
  large blocks of text.
- Every quantitative result must have a traceable source.
- Do not present proposed experiments as completed.
- Do not equate high graph connectivity with illicit activity.

There is no confirmed professor-imposed slide limit in
the project requirements reviewed so far.

---

## Slide 1 — Title

**Presenter:** Aymane

### On-slide content

- ChainTrace
- Bitcoin Transaction Graph: Tracing Illicit Funds
- NoSQL Databases
- Aymane Khoulali
- Ghizlane Chahid
- Mohamed Raiss
- Aya Cheqri
- Professor Anas Knari
- Academic Year 2026–2027

### Visual

- UIR College logo: `report/figures/uir-college.png`
- TICLab logo: `report/figures/ticlab.png`

### Speaker objective

Introduce the project, team, and investigation focus.

---

## Slide 2 — Problem and Objectives

**Presenter:** Aymane

### Key message

Bitcoin transaction relationships can be modeled as a
directed graph, supporting investigation of transaction
neighborhoods and structural network patterns.

### On-slide content

- Problem: investigating connected transaction networks.
- Graph modeling and multi-hop transaction tracing.
- Structural analytics and community detection.
- Reproducible Neo4j/PostgreSQL comparison.

### Visual

Simplified directed transaction-flow illustration.

### Evidence

- `report/chapters/01_introduction.tex`
- `docs/requirements.md`

### Presenter note

Explain that graph structure provides investigative
signals, not proof of illicit behavior.

---

## Slide 3 — Elliptic Dataset

**Presenter:** Ghizlane

### Key message

The Elliptic dataset supplies transaction attributes,
classification labels, time steps, and directed edges.

### On-slide content

Development subset:

- 58,097 transactions.
- 71,732 directed relationships.
- Time steps 1–10.
- 165 features per transaction.
- 524 illicit.
- 11,944 licit.
- 45,629 unknown.

Distinguish this validated subset from the full source
dataset of 203,769 transactions and 234,355 edges.

### Visual

`docs/figures/transaction_activity_by_time_step.png`

Optional:

`docs/figures/illicit_activity_over_time.png`

### Evidence

- `docs/dataset-exploration.md`
- `docs/data_dictionary.md`

### Status

Dataset statistics verified.
Final visual selection and narrative: Ghizlane.

---

## Slide 4 — Architecture and Graph Model

**Presenter:** Aymane

### Key message

ChainTrace converts validated transaction data into a
Neo4j graph while independently preparing a relational
PostgreSQL representation for comparison.

### On-slide content

- CSV sources.
- Python preprocessing and validation.
- Neo4j: Transaction nodes, FLOW_TO edges.
- PostgreSQL: transactions and tx_flow tables.
- Cypher/GDS versus SQL.
- Result-equivalence and performance evaluation.

### Visual

Adapt the architecture diagram from:

`report/chapters/03_architecture.tex`

### Evidence

- `docs/architecture.md`
- `docs/schema-design.md`
- `docs/decisions/001-transaction-graph-model.md`

### Presenter note

Clarify that the databases are independently loaded,
not distributed replicas.

---

## Slide 5 — Ingestion and Integrity

**Presenter:** Ghizlane

### Key message

Correct ingestion and data validation are prerequisites
for credible graph analysis and database comparison.

### On-slide content

- Classification normalization.
- Endpoint and identifier validation.
- Parameterized Neo4j batch writes.
- Transaction ID uniqueness constraint.
- Graph count verification.
- Consistent input data for SQL comparison.

### Visual

A compact pipeline with a validation checklist.

### Evidence

- `docs/ingestion-guide.md`
- `docs/ingestion-results.md`
- `docs/evidence/postgres-ingestion-results.json`

### Status

Implementation and recorded validation available.
Ghizlane to confirm final screenshots and explanation.

---

## Slide 6 — Graph Investigations and Analytics

**Presenter:** Mohamed

### Key message

Cypher and graph algorithms reveal structural
properties and transaction relationships.

### On-slide content

- Bounded upstream/downstream tracing.
- Fan-in and fan-out.
- Degree distribution.
- Sampled betweenness.
- Leiden and Louvain communities.

Recorded community detection results:

- Leiden: 198 communities.
- Louvain: 163 communities.
- Adjusted Rand Index: approximately 0.686.

### Visual

Use a validated graph result, community table,
or a carefully labeled sample network.

### Evidence

- `docs/evidence/phase4-real-data-analytics.md`
- `docs/graph-analysis-plan.md`
- `docs/cypher-query-design.md`

### Status

Recorded project results available.
Mohamed to verify presentation-specific interpretation
and visual choices.

---

## Slide 7 — Neo4j versus PostgreSQL

**Presenter:** Aya

### Key message

The same validated transaction relationships can be
queried through graph patterns or relational SQL.

### On-slide content

- Cypher traversal patterns.
- SQL recursive CTEs and indexed edge tables.
- Equivalent directed relationship semantics.
- Validation before timing.

Recorded evidence:

- Original benchmark: 431/431 equivalence cells passed.
- Separate local validation: 33 comparison cells,
  198 measured executions, zero mismatches.

### Visual

Side-by-side short Cypher and SQL examples,
plus a result-equivalence indicator.

### Evidence

- `docs/sql-comparison-plan.md`
- `docs/benchmark-results.md`
- `src/sql_comparison/benchmark.py`

### Presenter note

The two validation campaigns are distinct.

---

## Slide 8 — Performance Evaluation

**Presenter:** Aya

### Key message

Database performance depends on the workload,
schema, indexes, drivers, and measurement environment.

### On-slide content

- Development-subset benchmark.
- Warm-cache measurements.
- Query depth and transaction neighborhood size.
- PostgreSQL lower client-side latency in the
  documented original benchmark.
- Neo4j's concise traversal expressions.
- Effect of the PostgreSQL incoming-flow index.

### Visual

Primary:

`docs/figures/bench_q05_upstream_vs_k.png`

Secondary candidate:

`docs/figures/bench_e1_index.png`

### Evidence

- `docs/benchmark-results.md`
- `docs/benchmark-methodology.md`
- `docs/figures/`

### Presenter note

Do not claim Neo4j is universally slower or faster.

The original experiment compares specific configurations
and query workloads on the development subset.

---

## Slide 9 — Findings and Limitations

**Presenter:** Aymane

### Key message

ChainTrace demonstrates reproducible graph
investigation and relational comparison, while
revealing limitations important for interpretation.

### On-slide content

Findings:

- Validated directed transaction graph.
- Structural investigation using Cypher/GDS.
- SQL/Cypher equivalence.
- Workload-dependent performance trade-offs.

Limitations:

- Development subset rather than the full dataset.
- Anonymized transactions and many unknown labels.
- Benchmark environment and driver overhead.
- Standalone databases, not a distributed cluster.

### Visual

Two-column findings-versus-limitations layout.

### Evidence

- `docs/benchmark-results.md`
- `docs/distribution-consistency.md`
- `report/chapters/09_distribution.tex`

### Presenter note

Explain CAP briefly only if relevant to the oral defense:
network partitions create a consistency/availability
trade-off in distributed systems.

No distributed CAP classification has been experimentally
established for the current standalone prototype.

---

## Slide 10 — Conclusion and Future Work

**Presenters:** Aymane, followed by the team for questions

### Key message

ChainTrace combines a validated Bitcoin transaction
graph with reproducible SQL/Cypher comparison to
demonstrate graph modeling and investigation workflows.

### On-slide content

- What was implemented.
- What was validated.
- Main experimental takeaway.
- Future development opportunities.
- Questions.

Potential extensions:

- Broader dataset experiments.
- Further graph investigation workflows.
- More advanced visualizations.
- Scalability and deployment evaluation.

### Visual

One clean summary diagram or three key achievements.

### Evidence

- Final integrated report.
- Reviewed team contributions.
- Validated benchmark results.

### Status

Final wording pending integration of Chapters 4–8.

---

## Presenter Responsibilities

| Presenter | Slides | Focus |
|---|---|---|
| Aymane | 1, 2, 4, 9, 10 | Coordination, architecture, synthesis |
| Ghizlane | 3, 5 | Dataset and Neo4j ingestion |
| Mohamed | 6 | Graph investigations and analytics |
| Aya | 7, 8 | SQL comparison and benchmarks |

Every presenter should understand the complete system,
not only their assigned slides.

## Demonstration Preparation

Potential live demonstration components:

1. Confirm both database services are running.
2. Show representative graph node and relationship counts.
3. Execute a bounded Cypher traversal.
4. Explain the corresponding SQL approach.
5. Show validated benchmark evidence and plots.

Live execution should be rehearsed against the available
non-destructive dataset and configuration.

Avoid resetting databases during the presentation.

## Pending Before Final Slide Production

- Integrate and review Chapters 4–8.
- Verify final result interpretation with each owner.
- Select graph screenshots and benchmark figures.
- Confirm professor-specific timing requirements.
- Complete the conclusion.
- Verify cover and visual consistency.
- Rehearse the oral defense.

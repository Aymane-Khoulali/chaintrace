# ChainTrace — Requirements Specification

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds  
**Database:** Neo4j Community Edition  
**Status:** Draft — Pending team and dataset review

## 1. Business Context

ChainTrace is a graph-based investigation prototype designed
for a cryptocurrency compliance team.

Analysts need to explore Bitcoin transaction relationships,
trace flows connected to known illicit transactions, and
investigate potentially suspicious network structures.

The system uses the Elliptic Bitcoin Transaction Dataset.

## 2. Users

### Compliance Analyst
- Search for transactions by identifier.
- Trace incoming and outgoing transaction relationships.
- Investigate unusual transaction-network structures.
- Examine transactions connected to known illicit activity.

### Data Engineer
- Validate and preprocess the dataset.
- Import transactions and relationships into Neo4j.
- Verify graph integrity and ingestion completeness.

### Database / Performance Engineer
- Examine query execution plans.
- Evaluate indexes and traversal performance.
- Compare Neo4j queries with relational SQL equivalents.

## 3. Functional Requirements

FR-01: Store Bitcoin transactions as graph nodes.

FR-02: Represent transaction payment flows as directed edges.

FR-03: Preserve transaction identifiers, classification
labels, and temporal information.

FR-04: Search for transactions by identifier.

FR-05: Retrieve transactions within a configurable number
of hops from a known illicit transaction.

FR-06: Support incoming and outgoing transaction tracing.

FR-07: Identify fan-in, fan-out, and chain structures.

FR-08: Compute degree and betweenness centrality.

FR-09: Perform community detection and interpret results.

FR-10: Analyze query plans using EXPLAIN and PROFILE.

FR-11: Compare selected graph traversals against equivalent
SQL queries.

FR-12: Provide reproducible data ingestion and validation.

## 4. Query and Operation Workload

Frequency estimates describe the intended prototype workload,
not measured production traffic.

| ID | Query / Operation | Expected Frequency | Performance Need |
|---|---|---|---|
| Q01 | Find transaction by ID | High read | Fast indexed lookup |
| Q02 | Retrieve incoming transactions | High read | Efficient 1-hop traversal |
| Q03 | Retrieve outgoing transactions | High read | Efficient 1-hop traversal |
| Q04 | Find transactions within k hops of an illicit transaction | High read | Bounded, configurable traversal |
| Q05 | Trace upstream relationships | Medium read | Bounded multi-hop traversal |
| Q06 | Trace downstream relationships | Medium read | Bounded multi-hop traversal |
| Q07 | Identify high fan-in transactions | Medium read | Efficient degree aggregation |
| Q08 | Identify high fan-out transactions | Medium read | Efficient degree aggregation |
| Q09 | Detect transaction chains | Medium read | Controlled path expansion |
| Q10 | Calculate degree centrality | Low / batch read | Reproducible analysis |
| Q11 | Calculate betweenness centrality | Low / batch read | Resource-aware execution |
| Q12 | Detect transaction communities | Low / batch read | Reproducible algorithm |
| Q13 | Profile representative Cypher queries | Low / diagnostic | Execution-plan evidence |
| Q14 | Compare graph traversal with equivalent SQL | Low / benchmark | Fair, repeatable measurements |
| Q15 | Import and validate transaction graph | Low / batch write | Correctness and load-time measurement |

## 5. Non-Functional Requirements

NFR-01: Reproducibility
The graph must be rebuildable from the original dataset.

NFR-02: Data integrity
Transaction identifiers and relationships must be validated.

NFR-03: Performance
Measure representative query latency and ingestion time.
Evaluate the effect of at least one design choice.

NFR-04: Resource constraints
The system should run on a standard student laptop,
using a justified dataset subset when needed.

NFR-05: Maintainability
Use modular Python code, version control, tests,
and documented development procedures.

NFR-06: Interpretability
Network indicators must not be presented as definitive
evidence of criminal activity.

## 6. Database Design Principles

- Design the graph around the required investigation queries.
- Justify node labels, relationship direction, and properties.
- Evaluate appropriate uniqueness constraints and indexes.
- Consider and document rejected modeling alternatives.
- Compare the advantages and limitations of Neo4j and SQL.
- Discuss future distribution, replication, consistency,
  and CAP-related trade-offs.

## 7. Scope

### Mandatory
- Graph schema and documented design decisions.
- Reproducible ingestion and data validation.
- Required Cypher investigations.
- Centrality and community detection.
- Equivalent SQL traversal comparison.
- EXPLAIN / PROFILE and performance evaluation.
- Distribution and consistency discussion.
- Written report and oral presentation.

### Optional
- Interactive Streamlit investigation dashboard.
- Additional investigative visualizations.
- Extended graph algorithms and analysis.

## 8. Assumptions and Open Decisions

- Final dataset subset will be selected after exploration.
- The graph schema will be finalized after inspecting
  the actual dataset files.
- Traversal depth limits will be selected and tested.
- Graph analytics implementation depends on compatible
  algorithms and available hardware resources.
- Benchmark metrics will be measured rather than assumed.

## 9. Team Review

- Aymane: requirements, graph architecture, core tracing.
- Ghizlane: dataset structure, integrity, ingestion.
- Mohamed: graph patterns, centrality, communities.
- Aya: SQL equivalence, profiling, benchmarks.

Each member reviews the requirements relevant to their
workstream before the graph schema is finalized.
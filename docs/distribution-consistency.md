# ChainTrace — Distribution, Replication, and Consistency

**Project:** ChainTrace — Bitcoin Transaction Graph: Tracing Illicit Funds
**Status:** Final architectural analysis; future deployment options
**Owner:** Aymane Khoulali
**Date:** 2026-11-22

## 1. Purpose

This document examines the distribution, replication,
availability, consistency, and fault-tolerance implications
of ChainTrace.

The goal is to satisfy the project's distributed-systems
design requirements while distinguishing the implemented
prototype from possible future architectures.

No distributed cluster or replicated database deployment
has been implemented or benchmarked in ChainTrace.

## 2. Current Deployment Architecture

ChainTrace currently uses Docker Compose to operate:

- One Neo4j Community Edition database instance.
- One PostgreSQL 16 database instance.
- Python preprocessing, ingestion, analytics, and
  benchmarking scripts.
- Persistent Docker volumes for database storage.

Both databases contain equivalent representations of
the validated Elliptic development subset.

The databases serve different purposes:

| Database | Role |
|---|---|
| Neo4j | Primary graph investigation and analytics |
| PostgreSQL | Relational comparison and benchmarking |

They are not replicas of one another.

No automatic synchronization mechanism maintains
equivalence after independent database modifications.

The demonstrated equivalence is the result of importing
the same validated dataset and comparing the records.

Docker Compose provides local service orchestration,
not automatic distributed fault tolerance.

## 3. Distribution

Distribution means placing data, computation, or services
across multiple independently operating machines or nodes.

The present ChainTrace setup is not distributed across
database servers.

Its graph analytics and query execution operate on a
single Neo4j database instance.

A future distributed architecture might separate:

1. Dataset ingestion services
2. Graph query services
3. Analytical workloads
4. Database storage and replication
5. Monitoring and backup services

These separations introduce additional coordination,
networking, security, and operational complexity.

Distribution should be justified by measured workload
requirements rather than assumed necessary.

## 4. Replication

Replication maintains multiple copies of data to support
availability, recovery, or read scaling.

### 4.1 Potential advantages

- Improved recovery from server failures
- Read workload distribution where supported
- Reduced dependence on one physical server
- Maintenance with lower service disruption

### 4.2 Challenges

- Replication lag
- Coordination between copies
- Additional resource requirements
- Failure detection and recovery
- Consistency guarantees
- More complex backup and monitoring procedures

### 4.3 ChainTrace considerations

A future deployment might use a database edition or
managed service that supports the required clustering
and replication capabilities.

The current Neo4j Community Edition Docker configuration
does not implement such clustering.

PostgreSQL also runs as a standalone instance in the
current implementation.

PostgreSQL replication is a possible future design,
not a feature demonstrated by ChainTrace.

Replication should not be confused with backup.

A replica can propagate erroneous changes, whereas
properly managed backups provide historical recovery
points.

## 5. Data Consistency

Consistency concerns what database clients are allowed
to observe after data changes.

For ChainTrace, important invariants include:

- Unique transaction identifiers
- Valid directed relationship endpoints
- Correct transaction classifications
- Consistent feature-array ordering
- Complete and reproducible ingestion

The implemented Neo4j uniqueness constraint prevents
duplicate Transaction.tx_id property values.

The ingestion pipeline validates additional requirements
that are not enforced directly by this constraint.

### 5.1 Current transaction behavior

Neo4j batch writes are executed through database
transactions.

Each successfully committed batch is transactional,
but the complete multi-batch import is not one single
all-or-nothing transaction.

Therefore, a failure midway through ingestion could
leave previously committed batches present.

The project verifies the final data counts and
relationship integrity rather than assuming an
interrupted import was automatically rolled back.

### 5.2 Cross-database consistency

Neo4j and PostgreSQL do not participate in a distributed
transaction or coordinated commit protocol.

The current project imports the same source dataset
into both databases independently.

Cross-database equivalence is checked afterward.

For future mutable workloads, maintaining continuous
consistency would require an explicit synchronization
design, such as controlled event processing or a
single authoritative source of updates.

No such production synchronization pipeline is
currently implemented.

## 6. CAP Theorem

The CAP theorem concerns distributed data systems
experiencing network partitions.

Its three concepts are:

### Consistency (C)

A consistency guarantee in the CAP model means that
operations observe behavior equivalent to a single
up-to-date copy of the data.

This is distinct from the database notion of
maintaining schema constraints or valid relationships.

### Availability (A)

Every request to a non-failing node receives a
response, without a guarantee that the response
contains the latest data.

### Partition tolerance (P)

The system continues operating despite a network
partition separating communicating nodes.

### 6.1 The trade-off

When a network partition prevents nodes from
communicating, a distributed system cannot guarantee
both full CAP consistency and full CAP availability
for all operations.

A partitioned system may prioritize consistency by
rejecting or delaying some requests.

Alternatively, it may prioritize availability by
responding even when different nodes cannot guarantee
they hold the same latest state.

These decisions depend on the system design and
the requested operation.

CAP does not mean that every database permanently
chooses exactly two of three properties.

## 7. CAP Considerations for ChainTrace

The current ChainTrace databases are standalone
instances, not distributed replica clusters.

Consequently, categorizing this local deployment as
a demonstrated CP or AP distributed system would
be misleading.

For a future distributed investigation service,
the choice depends on the operation.

| Operation | Design priority |
|---|---|
| Creating or correcting transaction records | Consistent, validated updates |
| Retrieving authoritative classifications | Fresh and reliable information |
| Serving exploratory aggregate dashboards | Potentially tolerant of documented staleness |
| Running historical reproducible analyses | Stable dataset snapshots |
| Importing new dataset versions | Controlled publication and validation |

A partition-aware architecture could temporarily
reject authoritative writes when the necessary
coordination is unavailable.

Read-only analysis from explicitly versioned snapshots
could potentially remain available with well-defined
staleness.

These are proposed design considerations, not
implemented or experimentally verified behavior.

## 8. Partitioning and Graph Traversal

Partitioning divides a dataset across storage or
compute locations.

For a relational workload, some partitioning strategies
can use keys or temporal ranges to reduce the amount
of data scanned.

Graph partitioning is more complicated because
traversal queries follow relationships across nodes.

If connected transactions reside on different
machines, traversal may require network communication.

A poor graph partitioning strategy can create many
cross-partition edges, increasing latency and
coordination overhead.

Potential partitioning considerations include:

- Minimizing cross-partition relationships
- Preserving frequently traversed neighborhoods
- Balancing storage and query workload
- Supporting historical time-step filtering
- Measuring communication and rebalancing costs

The Elliptic time-step property could be investigated
as one partitioning dimension, but temporal grouping
alone does not guarantee efficient graph traversals.

ChainTrace has not implemented graph sharding or
distributed traversal execution.

## 9. Fault Tolerance and Recovery

Persistent Docker volumes retain database files
across ordinary container recreation.

They do not provide automatic replication,
point-in-time recovery, or protection from every
host-level failure.

A more resilient deployment would require:

- Scheduled and verified backups
- Restore testing
- Monitoring and alerting
- Clearly defined recovery objectives
- Suitable database replication where supported
- Documented failure and maintenance procedures
- Authentication and network access controls

Recovery Point Objective (RPO) defines the acceptable
amount of data loss measured in time.

Recovery Time Objective (RTO) defines the target
duration for restoring service.

Neither RPO nor RTO has been formally measured
for the ChainTrace prototype.

## 10. Performance and Scaling Trade-offs

Potential future scaling strategies include:

### Vertical scaling

Provide more CPU, memory, or storage capacity
to an individual database server.

This is relatively simple but remains constrained
by machine limits and single-server availability.

### Read scaling

Use suitable replication or caching approaches
to support additional read traffic.

The consistency implications must be documented.

### Workload separation

Run graph analytics separately from latency-sensitive
investigation queries.

This can reduce resource contention if supported
by the selected deployment design.

### Dataset reduction

Use validated subsets or sampling for development.

This improves practicality but limits how broadly
findings can be generalized.

ChainTrace currently relies on a validated temporal
subset for reproducible development experiments.

No claim of distributed scalability is supported
by the existing benchmarks.

## 11. Recommended Future Architecture

If ChainTrace evolved into a larger investigation
platform, the design process should be incremental:

1. Measure real query patterns and performance needs.
2. Define consistency and recovery requirements.
3. Choose a supported database deployment model.
4. Establish a source of truth for updates.
5. Separate analytical and interactive workloads
   where justified.
6. Introduce replication only with explicit
   consistency and recovery semantics.
7. Test network failures, recovery, and stale reads.
8. Rebenchmark using the target deployment and data.

Any future implementation must verify its actual
database edition and supported features.

## 12. Conclusion

The implemented ChainTrace architecture is a local,
non-clustered graph investigation prototype with
a separate relational comparison database.

Its strengths are reproducibility, validated graph
modeling, controlled data ingestion, graph analytics,
and independently verified SQL/Cypher equivalence.

Distribution and replication are future architectural
considerations rather than implemented capabilities.

CAP-related reasoning is relevant when considering
a future distributed deployment, particularly the
trade-off between consistency and availability
during network partitions.

The appropriate design must follow measured workload,
data-integrity, and operational requirements.

## 13. Supporting Documents

- `docs/requirements.md`
- `docs/architecture.md`
- `docs/schema-design.md`
- `docs/decisions/001-transaction-graph-model.md`
- `docs/benchmark-methodology.md`
- `docs/benchmark-results.md`
- `docs/evidence/local/2026-11-22-reproducibility.md`

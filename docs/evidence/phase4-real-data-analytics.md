# ChainTrace — Phase 4 Real-Data Analytics Validation

**Date:** 2026-11-15
**Reviewer:** Aymane Khoulali
**Branch:** feat/real-data-analytics-validation

## Environment

- Neo4j: 2026.10.1
- Database container: chaintrace-ingestion-review
- Dataset: Elliptic, time steps 1–10
- Transactions: 58,097
- Directed FLOW_TO relationships: 71,732

## 1. Fan-In Analysis

Executed:

`queries/cypher/patterns/fan_in.cypher`

Parameters:
- minInDegree: 3
- limit: 10

Top results:

| Transaction ID | Classification | Time step | In-degree |
|---|---|---|---:|
| 43388675 | licit | 10 | 284 |
| 68705820 | licit | 10 | 247 |
| 96576418 | licit | 7 | 239 |
| 225859042 | unknown | 5 | 212 |
| 279187194 | licit | 4 | 211 |
| 43397277 | licit | 10 | 182 |
| 68706499 | licit | 10 | 178 |
| 225711361 | unknown | 5 | 167 |
| 232438397 | licit | 1 | 160 |
| 121654821 | unknown | 6 | 154 |

Independent verification:
- Transaction 43388675 has 284 distinct incoming neighbors.
- Result: PASS

## 2. Fan-Out Analysis

Executed:

`queries/cypher/patterns/fan_out.cypher`

Parameters:
- minOutDegree: 3
- limit: 10

Top results:

| Transaction ID | Classification | Time step | Out-degree |
|---|---|---|---:|
| 89273 | licit | 1 | 288 |
| 565334 | licit | 10 | 90 |
| 1913117 | licit | 1 | 28 |
| 64998688 | unknown | 5 | 26 |
| 101617193 | unknown | 5 | 26 |
| 35275837 | unknown | 10 | 24 |
| 42728266 | unknown | 5 | 24 |
| 1003609 | licit | 8 | 23 |
| 2512477 | licit | 4 | 22 |
| 42728263 | unknown | 5 | 22 |

Independent verification:
- Transaction 89273 has 288 distinct outgoing neighbors.
- Result: PASS

## Interpretation

The examined graph contains transactions with high incoming
or outgoing connectivity.

These are structural properties of the Elliptic transaction
network. They do not independently establish suspicious or
illicit behavior.

## Limitations

- Only Elliptic time steps 1–10 were examined.
- Results do not represent the complete 49-step dataset.
- Degree distributions, bounded tracing, centrality,
  and community detection remain to be validated.

## Review Status

Fan-in and fan-out queries: PASS
Independent degree cross-checks: PASS

## 3. Degree Distribution

Executed:

`queries/cypher/patterns/degree_distribution.cypher`

Results:

| Metric | In-degree | Out-degree |
|---|---:|---:|
| P50 | 1 | 1 |
| P90 | 2.0 | 2.0 |
| P95 | 3.0 | 2.0 |
| P99 | 9.0 | 6.0 |
| Maximum | 284 | 288 |
| Average | 1.2346937019123156 | 1.2346937019123252 |

### Interpretation

The median transaction has one incoming and one outgoing
connection, while the upper tail contains transactions
with substantially higher connectivity.

The high maximum values relative to the percentiles
indicate a right-skewed degree distribution.

The average incoming and outgoing degrees agree within
floating-point precision, as expected for a directed
graph with 71,732 relationships and 58,097 nodes.

These findings describe graph structure and do not
establish illicit behavior.

### Validation Status

- Degree distribution query executed: PASS
- Maximum in-degree matches fan-in results: PASS
- Maximum out-degree matches fan-out results: PASS
- Average degree consistency: PASS

## 4. Real-Data Transaction Chain Tracing

### Path Discovery

A direct Cypher search on the development subset identified
the following two-hop transaction path:

34507328 -> 16134 -> 43478842

Classifications:
unknown -> unknown -> licit

All three transactions belong to time step 10.

### Start-to-End Investigation

Executed:

`queries/cypher/patterns/chain_start_to_end.cypher`

Parameters:
- startTxId: 34507328
- endTxId: 43478842
- maxDepth: 2
- limit: 10

Observed result:
- Transaction chain: [34507328, 16134, 43478842]
- Classifications: [unknown, unknown, licit]
- Time steps: [10, 10, 10]
- Hop count: 2

Independent verification:
- Both directed FLOW_TO relationships were confirmed.
- Matching path count: 1
- Result: PASS

### Start-Anchored Downstream Investigation

Executed:

`queries/cypher/patterns/chain_start_anchored.cypher`

Parameters:
- startTxId: 34507328
- maxDepth: 2
- limit: 20

Observed paths:

1. 34507328 -> 16134
   Hop count: 1
   Classifications: unknown -> unknown

2. 34507328 -> 16134 -> 43478842
   Hop count: 2
   Classifications: unknown -> unknown -> licit

3. 34507328 -> 16134 -> 43982996
   Hop count: 2
   Classifications: unknown -> unknown -> unknown

All observed transactions belong to time step 10.

### Validation and Interpretation

- Start-to-end tracing: PASS
- Start-anchored tracing: PASS
- Expected two-hop path reproduced: PASS
- Additional downstream branch discovered: PASS

These findings demonstrate bounded directed transaction
tracing on real Elliptic graph data.

The dataset does not provide sufficient information to
infer transferred amounts, wallet ownership, or criminal
activity from these paths alone.

## 5. Real-Data GDS Degree Centrality

### Environment

- Neo4j: 2026.10.1
- GDS: 2026.10.1
- Container: chaintrace-real-gds
- Dataset: Elliptic time steps 1–10
- Transactions: 58,097
- Directed relationships: 71,732

### Directed GDS Projection

Executed:

`queries/cypher/centrality/project_directed.cypher`

Results:
- Projection: chaintrace-directed
- Projected nodes: 58,097
- Projected relationships: 71,732
- Projection time: 712 ms
- Memory after projection: 836.5 MiB / 3 GiB

### Incoming Degree Centrality

Executed:

`queries/cypher/centrality/degree_in.cypher`

Top result:
- Transaction: 43388675
- Classification: licit
- In-degree: 284.0

The GDS top 10 matched the previously recorded
regular Cypher fan-in results.

Result: PASS

### Outgoing Degree Centrality

Executed:

`queries/cypher/centrality/degree_out.cypher`

Top result:
- Transaction: 89273
- Classification: licit
- Out-degree: 288.0

The GDS top 10 matched the previously recorded
regular Cypher fan-out results.

Result: PASS

### Total Degree Centrality

Executed:

`queries/cypher/centrality/degree_total.cypher`

Top results:

| Transaction ID | Classification | Total degree |
|---|---|---:|
| 89273 | licit | 289.0 |
| 43388675 | licit | 284.0 |
| 68705820 | licit | 247.0 |
| 96576418 | licit | 239.0 |
| 225859042 | unknown | 212.0 |
| 279187194 | licit | 211.0 |
| 43397277 | licit | 182.0 |
| 68706499 | licit | 178.0 |
| 225711361 | unknown | 167.0 |
| 232438397 | licit | 161.0 |

Maximum total degree: 289.0

Memory after centrality queries:
989.9 MiB / 3 GiB

### Cross-Validation

- GDS incoming-degree top 10 matches regular Cypher: PASS
- GDS outgoing-degree top 10 matches regular Cypher: PASS
- Directed projection node count: PASS
- Directed projection relationship count: PASS

### Interpretation

Degree centrality identifies highly connected
transactions within the examined graph.

High connectivity does not independently establish
illicit activity or reveal transferred amounts.

## 6. Real-Data Community Detection

### Environment

- Neo4j: 2026.10.1
- GDS: 2026.10.1
- Container: chaintrace-real-gds
- Dataset: Elliptic time steps 1–10

### Undirected GDS Projection

Executed:

`queries/cypher/communities/project_undirected.cypher`

Results:
- Projection: chaintrace-undirected
- Nodes: 58,097
- Projected relationships: 143,464
- Projection time: 140 ms
- Memory after projection: 1,005 MiB / 3 GiB

### Leiden Community Detection

Executed:

`queries/cypher/communities/leiden.cypher`

Output:
`/tmp/chaintrace-leiden-real.csv`

Results:
- Transactions assigned: 58,097
- Unique transaction IDs: 58,097
- Duplicate IDs: 0
- Communities detected: 198
- Largest community: 3,294 transactions
- Smallest community: 9 transactions
- Singleton communities: 0

Top five communities:

| Community ID | Transactions |
|---|---:|
| 149 | 3,294 |
| 4 | 3,000 |
| 60 | 2,949 |
| 98 | 2,537 |
| 47 | 2,339 |

Classification totals:
- Licit: 11,944
- Illicit: 524
- Unknown: 45,629

Result: PASS

### Louvain Community Detection

Executed:

`queries/cypher/communities/louvain.cypher`

Output:
`/tmp/chaintrace-louvain-real.csv`

Results:
- Transactions assigned: 58,097
- Unique transaction IDs: 58,097
- Duplicate IDs: 0
- Communities detected: 163
- Largest community: 3,203 transactions
- Smallest community: 9 transactions
- Singleton communities: 0

Top five communities:

| Community ID | Transactions |
|---|---:|
| 29133 | 3,203 |
| 31690 | 3,006 |
| 21146 | 2,586 |
| 9 | 2,229 |
| 37765 | 2,144 |

Classification totals:
- Licit: 11,944
- Illicit: 524
- Unknown: 45,629

Result: PASS

### Algorithm Comparison

| Metric | Leiden | Louvain |
|---|---:|---:|
| Assigned transactions | 58,097 | 58,097 |
| Detected communities | 198 | 163 |
| Largest community | 3,294 | 3,203 |
| Smallest community | 9 | 9 |
| Singleton communities | 0 | 0 |

Both algorithms assigned the same 58,097 transaction IDs.

Louvain produced fewer communities than Leiden in
this execution.

Community identifiers are algorithm-specific and
must not be compared directly.

A full membership-similarity or modularity analysis
has not yet been performed.

### Limitations

Results cover only Elliptic time steps 1–10.

Community membership alone does not establish
illicit activity, wallet ownership, or criminal
association.

## 7. Leiden–Louvain Membership Similarity

### Method

Compared the transaction-to-community assignments produced
by Leiden and Louvain on the same undirected GDS projection.

Used the Adjusted Rand Index (ARI), calculated from the
contingency table of community assignments.

The calculation is invariant to community ID labels.

### Results

- Transactions compared: 58,097
- Leiden communities: 198
- Louvain communities: 163
- Adjusted Rand Index: 0.686216

Both outputs contained exactly the same transaction IDs,
with no duplicates.

### Largest Leiden Community Overlap

Leiden community 149:
- Total transactions: 3,294

Overlap with Louvain communities:

| Louvain community | Shared transactions |
|---|---:|
| 29133 | 2,831 |
| 29409 | 207 |
| 27946 | 78 |
| 30834 | 64 |
| 27602 | 31 |

The largest overlap is 2,831 / 3,294 = 85.94%.

The remaining 463 transactions are distributed across
other Louvain communities.

### Interpretation

The ARI indicates substantial agreement between the
two community partitions, despite their different
numbers of detected communities.

The overlap analysis shows that the largest Leiden
community shares most of its members with one Louvain
community, but the partitions are not identical.

An ARI of 0.686216 does not mean that 68.62% of
transactions received identical community assignments.

### Limitations

These results are from one execution on Elliptic time
steps 1–10.

Algorithm stability across multiple runs and community
quality metrics have not yet been evaluated.

Community membership alone does not establish
illicit behavior.

## 8. Real-Data Sampled Betweenness Centrality

### Environment and Configuration

- Neo4j: 2026.10.1
- GDS: 2026.10.1
- Container: chaintrace-real-gds
- Directed projection: chaintrace-directed
- Transactions: 58,097
- Directed relationships: 71,732

Executed:

`queries/cypher/centrality/betweenness.cypher`

Parameters:
- samplingSize: 100
- samplingSeed: 42
- concurrency: 1

This is sampled, approximate betweenness centrality,
not exact all-source betweenness.

### Pre-Execution Memory Assessment

GDS estimated memory:
- 4,312 KiB

Container memory before execution:
- 1.144 GiB / 3 GiB

Container memory after execution:
- 1.136 GiB / 3 GiB

The memory estimate concerns algorithm requirements,
not total container memory or execution time.

### Results

Output:
`/tmp/chaintrace-betweenness-real.csv`

| Rank | Transaction ID | Classification | Betweenness |
|---|---|---|---:|
| 1 | 121502656 | unknown | 1434.0 |
| 2 | 8962265 | unknown | 1425.0 |
| 3 | 118269940 | unknown | 1419.0 |
| 4 | 73543982 | unknown | 1416.0 |
| 5 | 121502919 | unknown | 1413.0 |
| 6 | 121502929 | unknown | 1404.0 |
| 7 | 121502932 | unknown | 1401.0 |
| 8 | 88214724 | unknown | 1397.0 |
| 9 | 121502997 | unknown | 1394.0 |
| 10 | 121503064 | unknown | 1388.0 |

### Score Statistics

- Transactions scored: 58,097
- Unique transaction IDs: 58,097
- Duplicate IDs: 0
- Maximum score: 1434.0
- Minimum score: 0.0
- Positive-score transactions: 4,196
- Zero-score transactions: 53,901

All scores were finite, nonnegative, and sorted
in descending order.

All ten highest-scoring transactions have
classification unknown.

### Validation

- Full transaction coverage: PASS
- Unique transaction IDs: PASS
- Classification totals consistent with ingestion: PASS
- Finite nonnegative scores: PASS
- Descending score order: PASS
- Memory limit respected: PASS

### Interpretation and Limitations

The highest-ranked transactions appear frequently
on shortest paths sampled by the algorithm.

A zero sampled-betweenness score does not necessarily
imply zero exact betweenness.

The results depend on sampling configuration and
cover only the Elliptic development subset.

High betweenness or unknown classification does not
establish illicit activity, wallet ownership, or
criminal involvement.

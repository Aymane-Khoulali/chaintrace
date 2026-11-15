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

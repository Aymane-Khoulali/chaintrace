# ChainTrace — SQL Synthetic Validation (Option C)

**Author:** Aya Cheqri
**Date:** 2026-11-17
**Related issue:** #8

## Environment

- PostgreSQL 16 (Docker image `postgres:16`, disposable container `chaintrace-pg-test`, port 5433)
- No Elliptic data loaded; nothing shared with the team's Neo4j database
- Test graph: same fixture as `docs/cypher-query-design.md` §11 —
  16 transactions (ids -900001 to -900016), 15 directed relationships,
  including a fan-in/fan-out hub (-900004), a chain (-900008 → -900010)
  and two cycles (-900011/12/13 and -900014/15/16)
- Neo4j stores `features = []` for this fixture; PostgreSQL stores 165 zeros
  because of the `cardinality(features) = 165` constraint. No compared
  query reads features.

## Files

| File | Purpose |
| --- | --- |
| `sql_comparison/schema.sql` | tables `transactions`, `tx_flow`, incoming-flow index |
| `sql_comparison/synthetic_graph.sql` | loads the 16-node fixture (re-runnable) |
| `sql_comparison/synthetic_checks.sql` | runs each query and compares with expected rows |

## How to reproduce

```powershell
docker run --name chaintrace-pg-test -e POSTGRES_PASSWORD=test -e POSTGRES_DB=chaintrace -p 5433:5432 -d postgres:16
docker cp sql_comparison\schema.sql chaintrace-pg-test:/schema.sql
docker cp sql_comparison\synthetic_graph.sql chaintrace-pg-test:/synthetic_graph.sql
docker cp sql_comparison\synthetic_checks.sql chaintrace-pg-test:/synthetic_checks.sql
docker exec chaintrace-pg-test psql -U postgres -d chaintrace -f /schema.sql
docker exec chaintrace-pg-test psql -U postgres -d chaintrace -f /synthetic_graph.sql
docker exec chaintrace-pg-test psql -U postgres -d chaintrace -f /synthetic_checks.sql
```

## Results — 15 / 15 PASS

| Check | Expected | Result |
| --- | --- | --- |
| Load counts | 16 transactions, 15 relationships | PASS |
| Constraints | duplicate edge, self-loop, missing endpoint, bad label, wrong feature count rejected | PASS |
| Q01 lookup -900010 | (-900010, illicit, 3) | PASS |
| Q02 incoming -900004 | -900001, -900002, -900003 | PASS |
| Q03 outgoing -900004 | -900005, -900006, -900007 | PASS |
| Q05 upstream -900004, k=2 | 3 transactions at depth 1 | PASS |
| Q05 upstream -900014, k=3 | -900016:1, -900013:1, -900015:2, -900012:2, -900011:3 | PASS |
| Q06 downstream -900008, k=3 | -900009:1, -900010:2 (same as Mohamed §8.1) | PASS |
| Q06 downstream -900011, k=3 | -900012:1, -900013:2, -900014:3 (seed excluded) | PASS |
| Q06 downstream -900011, k=6 | 5 transactions, depths 1–5 | PASS |
| Q07 fan-in ≥ 3 | -900004 (3) — same as Neo4j | PASS |
| Q08 fan-out ≥ 3 | -900004 (3) — same as Neo4j | PASS |
| Q08 fan-out ≥ 2 | -900004 (3), -900013 (2) | PASS |
| 2-hop self-join -900008 | -900010 | PASS |
| 3-hop self-join -900011 | -900011, -900014 | PASS |

## Path-semantics observations

- **Cycles:** the recursive CTE terminates thanks to the depth bound and
  returns each transaction once with its minimum depth; the seed is excluded.
- **3-hop self-join from -900011** returns -900011 itself (walk around the
  cycle). Cypher `*3` (relationship-unique) would also return it, but
  Mohamed's query with the node-unique predicate would not. The final
  benchmark must fix one rule for both systems (to agree with Aymane).

## Limitations

- Correctness only: a 16-node graph is too small for performance conclusions.
- Neo4j/PostgreSQL result-hash comparison will be done once the shared
  Cypher queries are finalized.

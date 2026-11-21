# Benchmark results — run 20261121T100450Z

Environment: {'python': '3.12.10', 'os': 'Windows-11-10.0.26300-SP0', 'postgres': 'PostgreSQL 16.16 (Debian 16.16-1.pgdg13+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 14.2.0-19) 14.2.0, 64-bit', 'neo4j': 'Neo4j/2026.10.1'}

Parameters: {'max_k': 6, 'repeats': 10, 'warmup': 3, 'seeds': 10, 'hubs': 5}

Cells with identical SQL/Cypher results: 431/431

## Downstream tracing (Q06) — 5 deepest seeds

| k | median_rows | postgres_ms | neo4j_client_ms | neo4j_server_ms | pg_over_neo4j_client |
| --- | --- | --- | --- | --- | --- |
| 1 | 14 | 0.784 | 3.195 | 1.000 | 0.245 |
| 2 | 92 | 1.162 | 10.003 | 1.500 | 0.116 |
| 3 | 207 | 1.800 | 9.525 | 1.000 | 0.189 |
| 4 | 222 | 2.222 | 18.705 | 2.000 | 0.119 |
| 5 | 223 | 2.482 | 17.435 | 2.000 | 0.142 |
| 6 | 223 | 3.169 | 14.384 | 2.000 | 0.220 |

## Upstream tracing (Q05) — 5 deepest seeds

| k | median_rows | postgres_ms | neo4j_client_ms | neo4j_server_ms | pg_over_neo4j_client |
| --- | --- | --- | --- | --- | --- |
| 1 | 182 | 1.081 | 10.201 | 1.000 | 0.106 |
| 2 | 335 | 1.704 | 15.251 | 2.000 | 0.112 |
| 3 | 503 | 2.350 | 20.024 | 2.000 | 0.117 |
| 4 | 635 | 2.294 | 24.824 | 2.000 | 0.092 |
| 5 | 707 | 2.804 | 26.851 | 2.000 | 0.104 |
| 6 | 759 | 3.021 | 26.704 | 2.000 | 0.113 |

## Lookups, 1-hop and fixed-depth self-joins (all seeds)

| query | postgres_ms | neo4j_client_ms | neo4j_server_ms | neo4j_driver_overhead_ms |
| --- | --- | --- | --- | --- |
| Q01_lookup | 0.774 | 2.750 | 1.000 | 1.750 |
| Q02_incoming | 0.803 | 3.551 | 1.000 | 2.551 |
| Q03_outgoing | 0.757 | 3.002 | 1.000 | 2.002 |
| SJ2_selfjoin | 0.818 | 3.389 | 1.000 | 2.389 |
| SJ3_selfjoin | 0.851 | 3.077 | 1.000 | 2.077 |

## Fan-in / fan-out

| query | postgres_ms | neo4j_client_ms | neo4j_server_ms |
| --- | --- | --- | --- |
| fan_in >= 5 | 29.584 | 34.034 | 26.000 |
| fan_in >= 10 | 22.466 | 32.641 | 25.500 |
| fan_in >= 20 | 20.158 | 28.923 | 23.500 |
| fan_out >= 5 | 20.845 | 37.701 | 29.000 |
| fan_out >= 10 | 21.234 | 31.255 | 24.500 |
| fan_out >= 20 | 20.844 | 28.744 | 25.000 |

## Experiment E1 — incoming-flow index

| state | k | median_of_medians_ms | plan_scans | shared_blocks |
| --- | --- | --- | --- | --- |
| with_index | 1 | 0.704 | ['Index Only Scan'] | 20 |
| with_index | 3 | 0.741 | ['Index Only Scan'] | 56 |
| with_index | 6 | 0.740 | ['Index Only Scan'] | 56 |
| without_index | 1 | 8.806 | ['Seq Scan'] | 1946 |
| without_index | 3 | 9.532 | ['Seq Scan'] | 4268 |
| without_index | 6 | 9.713 | ['Seq Scan'] | 4268 |

## Ingestion (same machine)

| System | Seconds |
| --- | ---: |
| PostgreSQL (COPY) | 26.194 |
| Neo4j (batched MERGE) | 48.189 |

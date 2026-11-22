# ChainTrace — PostgreSQL Setup (SQL Comparison)

**Owner:** Aya Cheqri
**Related issue:** #8

PostgreSQL runs next to Neo4j in `docker-compose.yml` for the SQL vs
Neo4j comparison. Both services are bound to `127.0.0.1` only.

## Configuration

Add to your local `.env` (see `.env.example`; never commit `.env`):

```
PG_HOST=localhost
PG_PORT=5432
PG_DB=chaintrace
PG_USER=chaintrace
PG_PASSWORD=your_password
```

If port 5432 is unavailable (for example, reserved by Windows or used by a
local PostgreSQL), set another host port, e.g. `PG_PORT=55432`.

Server settings fixed for the benchmarks (see `docs/benchmark-methodology.md`):
`shared_buffers=1GB`, `work_mem=64MB`, `effective_cache_size=2GB`, `jit=off`,
container limits 2 CPUs / 3 GB RAM.

## Start and verify

```powershell
docker compose up -d postgres
docker exec chaintrace-postgres psql -U chaintrace -d chaintrace -c "SELECT version();" -c "SHOW shared_buffers;" -c "SHOW jit;"
```

Verified on 2026-11-20: PostgreSQL 16.16, `shared_buffers = 1GB`, `jit = off`.

## Stop

```powershell
docker compose stop postgres
```

Data is kept in the `postgres_data` Docker volume.

## Load the development subset

Requires the Elliptic CSV files in `data/raw/elliptic/` (see
`docs/ingestion-guide.md`) and the Python 3.12 environment.

```powershell
python -m src.sql_comparison.load_postgres            # time steps 1-10
python -m src.sql_comparison.load_postgres --replace  # reload (empties transactions and tx_flow only)
```

The loader reuses `src/ingestion` (same subset, labels, validation and
feature order as Neo4j), loads with `COPY`, verifies counts and saves
`docs/evidence/postgres-ingestion-results.json`.

Results on 2026-11-20/21 (Windows 11, Docker Desktop, PostgreSQL 16.16):

| Run | Transactions | Relationships | ANALYZE | Total |
| --- | ---: | ---: | ---: | ---: |
| 1 | 20.36 s | 1.28 s | 0.43 s | 22.07 s |
| 2 | 23.58 s | 2.05 s | 0.57 s | 26.19 s |

Loaded: 58,097 transactions, 71,732 relationships
(524 illicit, 11,944 licit, 45,629 unknown), identical to the
dataset exploration and the Neo4j ingestion. Table sizes:
`transactions` 97 MB, `tx_flow` 9 MB.

These timings are not yet comparable with the Neo4j timings in PR #12,
which were measured on other machines; both systems will be measured
on the same machine during the benchmark.

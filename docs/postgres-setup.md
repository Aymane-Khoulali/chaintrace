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

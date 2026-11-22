"""SQL vs Cypher benchmark for ChainTrace (Option C).

Runs equivalent PostgreSQL and Neo4j queries on the same loaded data,
checks that both return identical results (SHA-256 of the canonical result),
and measures repeated client-side latencies.

Steps:
  1. data equivalence check (nodes, labels, time steps, edges, feature sample)
  2. deterministic seed selection (saved to benchmarks/seeds.json)
  3. latency benchmark (warm cache, warm-up runs discarded)
  4. experiment E1: PostgreSQL upstream tracing with vs without the incoming index
  5. execution plans: PostgreSQL EXPLAIN (ANALYZE, BUFFERS), Neo4j PROFILE

Usage (both containers running, data loaded in both):
    python -m src.sql_comparison.benchmark --max-k 3
    python -m src.sql_comparison.benchmark --max-k 6
    python -m src.sql_comparison.benchmark --max-k 3 --repeats 3 --seeds 3   # quick test
"""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from neo4j import Query

from src.ingestion.load_neo4j import create_driver
from src.sql_comparison.load_postgres import connect as pg_connect

RESULTS_DIR = Path("benchmarks/results")
SEEDS_FILE = Path("benchmarks/seeds.json")
RANDOM_SEED = 42
TIMEOUT_S = 60
MAX_ALLOWED_K = 6

# ---------------------------------------------------------------------------
# Query pairs. Each returns rows that are normalized before hashing.
# Path rule for both systems: reachable transactions with their minimum hop
# count, seed excluded (identical under node-simple paths, relationship-unique
# paths and SQL walks, because a shortest path never repeats a node).
# ---------------------------------------------------------------------------

SQL = {
    "Q01_lookup": """
        SELECT tx_id, classification, time_step FROM transactions WHERE tx_id = %(tx_id)s
    """,
    "Q02_incoming": """
        SELECT src_tx_id FROM tx_flow WHERE dst_tx_id = %(tx_id)s ORDER BY src_tx_id
    """,
    "Q03_outgoing": """
        SELECT dst_tx_id FROM tx_flow WHERE src_tx_id = %(tx_id)s ORDER BY dst_tx_id
    """,
    "Q06_downstream": """
        WITH RECURSIVE reach (tx_id, depth) AS (
            SELECT dst_tx_id, 1 FROM tx_flow WHERE src_tx_id = %(tx_id)s
          UNION
            SELECT f.dst_tx_id, r.depth + 1 FROM reach r
            JOIN tx_flow f ON f.src_tx_id = r.tx_id
            WHERE r.depth < %(k)s
        )
        SELECT tx_id, MIN(depth) FROM reach WHERE tx_id <> %(tx_id)s
        GROUP BY tx_id ORDER BY tx_id
    """,
    "Q05_upstream": """
        WITH RECURSIVE reach (tx_id, depth) AS (
            SELECT src_tx_id, 1 FROM tx_flow WHERE dst_tx_id = %(tx_id)s
          UNION
            SELECT f.src_tx_id, r.depth + 1 FROM reach r
            JOIN tx_flow f ON f.dst_tx_id = r.tx_id
            WHERE r.depth < %(k)s
        )
        SELECT tx_id, MIN(depth) FROM reach WHERE tx_id <> %(tx_id)s
        GROUP BY tx_id ORDER BY tx_id
    """,
    "SJ2_selfjoin": """
        SELECT DISTINCT f2.dst_tx_id FROM tx_flow f1
        JOIN tx_flow f2 ON f2.src_tx_id = f1.dst_tx_id
        WHERE f1.src_tx_id = %(tx_id)s
          AND f2.dst_tx_id <> f1.src_tx_id
        ORDER BY 1
    """,
    "SJ3_selfjoin": """
        SELECT DISTINCT f3.dst_tx_id FROM tx_flow f1
        JOIN tx_flow f2 ON f2.src_tx_id = f1.dst_tx_id
        JOIN tx_flow f3 ON f3.src_tx_id = f2.dst_tx_id
        WHERE f1.src_tx_id = %(tx_id)s
          AND f2.dst_tx_id <> f1.src_tx_id
          AND f3.dst_tx_id NOT IN (f1.src_tx_id, f1.dst_tx_id)
        ORDER BY 1
    """,
    "Q07_fan_in": """
        SELECT dst_tx_id, count(*) AS n FROM tx_flow
        GROUP BY dst_tx_id HAVING count(*) >= %(min_degree)s
        ORDER BY n DESC, dst_tx_id LIMIT 100
    """,
    "Q08_fan_out": """
        SELECT src_tx_id, count(*) AS n FROM tx_flow
        GROUP BY src_tx_id HAVING count(*) >= %(min_degree)s
        ORDER BY n DESC, src_tx_id LIMIT 100
    """,
}

CYPHER = {
    "Q01_lookup": """
        MATCH (t:Transaction {tx_id: $tx_id})
        RETURN t.tx_id, t.classification, t.time_step
    """,
    "Q02_incoming": """
        MATCH (s:Transaction)-[:FLOW_TO]->(:Transaction {tx_id: $tx_id})
        RETURN s.tx_id ORDER BY s.tx_id
    """,
    "Q03_outgoing": """
        MATCH (:Transaction {tx_id: $tx_id})-[:FLOW_TO]->(d:Transaction)
        RETURN d.tx_id ORDER BY d.tx_id
    """,
    # {k} is replaced by a validated integer (1..6), never by user text.
    "Q06_downstream": """
        MATCH p = (s:Transaction {tx_id: $tx_id})-[:FLOW_TO*1..{k}]->(t:Transaction)
        WHERE t <> s
        RETURN t.tx_id, min(length(p)) ORDER BY t.tx_id
    """,
    "Q05_upstream": """
        MATCH p = (t:Transaction)-[:FLOW_TO*1..{k}]->(s:Transaction {tx_id: $tx_id})
        WHERE t <> s
        RETURN t.tx_id, min(length(p)) ORDER BY t.tx_id
    """,
    "SJ2_selfjoin": """
        MATCH (a:Transaction {tx_id: $tx_id})-[:FLOW_TO]->(b)-[:FLOW_TO]->(c:Transaction)
        WHERE c <> a
        RETURN DISTINCT c.tx_id ORDER BY c.tx_id
    """,
    "SJ3_selfjoin": """
        MATCH (a:Transaction {tx_id: $tx_id})-[:FLOW_TO]->(b)-[:FLOW_TO]->(c)-[:FLOW_TO]->(d:Transaction)
        WHERE c <> a AND d <> a AND d <> b
        RETURN DISTINCT d.tx_id ORDER BY d.tx_id
    """,
    "Q07_fan_in": """
        MATCH (t:Transaction)
        WITH t, COUNT { ()-[:FLOW_TO]->(t) } AS n
        WHERE n >= $min_degree
        RETURN t.tx_id, n ORDER BY n DESC, t.tx_id LIMIT 100
    """,
    "Q08_fan_out": """
        MATCH (t:Transaction)
        WITH t, COUNT { (t)-[:FLOW_TO]->() } AS n
        WHERE n >= $min_degree
        RETURN t.tx_id, n ORDER BY n DESC, t.tx_id LIMIT 100
    """,
}


def canonical_hash(rows) -> tuple[int, str]:
    norm = sorted(
        [list(r) for r in rows],
        key=lambda r: json.dumps(r, sort_keys=True, default=str),
    )
    payload = json.dumps(norm, separators=(",", ":"), default=str)
    return len(norm), hashlib.sha256(payload.encode()).hexdigest()


class Systems:
    def __init__(self):
        self.pg = pg_connect()
        self.pg.autocommit = True
        self.pg.execute(f"SET statement_timeout = '{TIMEOUT_S}s'")
        self.driver = create_driver()
        self.driver.verify_connectivity()
        self.database = os.getenv("NEO4J_DATABASE", "neo4j")
        # One long-lived session, like the single PostgreSQL connection,
        # so neither system pays a per-query connection/session setup cost.
        self.session = self.driver.session(database=self.database)

    def close(self):
        self.session.close()
        self.pg.close()
        self.driver.close()

    def run_sql(self, name, params):
        with self.pg.cursor() as cur:
            cur.execute(SQL[name], params)
            return cur.fetchall()

    def cypher_text(self, name, params):
        text = CYPHER[name]
        if "{k}" in text:
            k = params["k"]
            if not (isinstance(k, int) and 1 <= k <= MAX_ALLOWED_K):
                raise ValueError(f"invalid depth {k}")
            text = text.replace("{k}", str(k))
        return text

    def run_cypher(self, name, params):
        query = Query(self.cypher_text(name, params), timeout=TIMEOUT_S)
        result = self.session.run(query, {p: v for p, v in params.items() if p != "k"})
        rows = [tuple(record.values()) for record in result]
        summary = result.consume()
        server_ms = (getattr(summary, "result_available_after", 0) or 0) + (
            getattr(summary, "result_consumed_after", 0) or 0)
        return rows, server_ms


def features_match(a: dict, b: dict) -> bool:
    if a.keys() != b.keys():
        return False
    return all(
        len(a[k]) == len(b[k]) and all(math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12)
                                       for x, y in zip(a[k], b[k]))
        for k in a
    )


# ---------------------------------------------------------------------------
# 1. Data equivalence
# ---------------------------------------------------------------------------

def check_data_equivalence(sy: Systems) -> dict:
    print("\n[1/5] Data equivalence check ...")
    with sy.pg.cursor() as cur:
        cur.execute("SELECT tx_id, classification, time_step FROM transactions")
        pg_nodes = set(cur.fetchall())
        cur.execute("SELECT src_tx_id, dst_tx_id FROM tx_flow")
        pg_edges = set(cur.fetchall())

    with sy.driver.session(database=sy.database) as s:
        neo_nodes = {
            tuple(r.values()) for r in s.run(
                "MATCH (t:Transaction) RETURN t.tx_id, t.classification, t.time_step")
        }
        neo_edges = {
            tuple(r.values()) for r in s.run(
                "MATCH (a:Transaction)-[:FLOW_TO]->(b:Transaction) RETURN a.tx_id, b.tx_id")
        }

    sample_ids = random.Random(RANDOM_SEED).sample(sorted(n[0] for n in pg_nodes), 200)
    with sy.pg.cursor() as cur:
        cur.execute("SELECT tx_id, features FROM transactions WHERE tx_id = ANY(%s)", (sample_ids,))
        pg_feat = {tx: list(f) for tx, f in cur.fetchall()}
    with sy.driver.session(database=sy.database) as s:
        neo_feat = {
            r["id"]: list(r["f"]) for r in s.run(
                "MATCH (t:Transaction) WHERE t.tx_id IN $ids RETURN t.tx_id AS id, t.features AS f",
                ids=sample_ids)
        }

    cycles = None
    try:
        with sy.pg.cursor() as cur:
            # nodes that can reach themselves in <= 6 hops (DAG check on the subset)
            cur.execute("""
                WITH RECURSIVE w (start_id, tx_id, depth) AS (
                    SELECT src_tx_id, dst_tx_id, 1 FROM tx_flow
                  UNION
                    SELECT w.start_id, f.dst_tx_id, w.depth + 1 FROM w
                    JOIN tx_flow f ON f.src_tx_id = w.tx_id WHERE w.depth < 6
                )
                SELECT count(DISTINCT start_id) FROM w WHERE start_id = tx_id
            """)
            cycles = cur.fetchone()[0]
    except Exception as exc:  # e.g. statement timeout: informative only
        cycles = f"not computed ({type(exc).__name__})"

    report = {
        "pg_transactions": len(pg_nodes),
        "neo4j_transactions": len(neo_nodes),
        "pg_relationships": len(pg_edges),
        "neo4j_relationships": len(neo_edges),
        "nodes_identical": pg_nodes == neo_nodes,
        "edges_identical": pg_edges == neo_edges,
        "feature_sample_size": len(sample_ids),
        "features_identical_on_sample": features_match(pg_feat, neo_feat),
        "nodes_on_short_cycles_k6": cycles,
    }
    for key, value in report.items():
        print(f"   {key}: {value}")
    if not (report["nodes_identical"] and report["edges_identical"]
            and report["features_identical_on_sample"]):
        raise RuntimeError("PostgreSQL and Neo4j do not contain the same data. Stop.")
    print("   PASS — both databases contain the same data.")
    return report


# ---------------------------------------------------------------------------
# 2. Seeds
# ---------------------------------------------------------------------------

def reach_within(adj: dict, start, max_depth: int = MAX_ALLOWED_K) -> int:
    seen, frontier = {start}, [start]
    for _ in range(max_depth):
        frontier = [m for n in frontier for m in adj.get(n, ()) if m not in seen]
        seen.update(frontier)
        if not frontier:
            break
    return len(seen) - 1


def select_seeds(sy: Systems, n_illicit: int, n_hubs: int) -> dict:
    print("\n[2/5] Selecting seeds ...")
    with sy.pg.cursor() as cur:
        cur.execute("""
            SELECT t.tx_id FROM transactions t
            WHERE t.classification = 'illicit'
              AND EXISTS (SELECT 1 FROM tx_flow f WHERE f.src_tx_id = t.tx_id OR f.dst_tx_id = t.tx_id)
            ORDER BY t.tx_id
        """)
        illicit = [r[0] for r in cur.fetchall()]
        cur.execute("""
            SELECT tx_id FROM (
                SELECT src_tx_id AS tx_id FROM tx_flow
                UNION ALL SELECT dst_tx_id FROM tx_flow) d
            GROUP BY tx_id ORDER BY count(*) DESC, tx_id LIMIT %s
        """, (n_hubs,))
        hubs = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT src_tx_id, dst_tx_id FROM tx_flow")
        out_adj, in_adj = {}, {}
        for a, b in cur.fetchall():
            out_adj.setdefault(a, []).append(b)
            in_adj.setdefault(b, []).append(a)
    # transactions with the largest 6-hop downstream / upstream reach,
    # so that the depth experiments return non-trivial result sets
    down = sorted(out_adj, key=lambda t: (-reach_within(out_adj, t), t))[:n_hubs]
    up = sorted(in_adj, key=lambda t: (-reach_within(in_adj, t), t))[:n_hubs]
    rng = random.Random(RANDOM_SEED)
    seeds = {
        "random_seed": RANDOM_SEED,
        "illicit": sorted(rng.sample(illicit, min(n_illicit, len(illicit)))),
        "hubs": hubs,
        "deep_downstream": down,
        "deep_upstream": up,
        "reach_6_hops": {
            "downstream": {t: reach_within(out_adj, t) for t in down},
            "upstream": {t: reach_within(in_adj, t) for t in up},
        },
    }
    SEEDS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SEEDS_FILE.write_text(json.dumps(seeds, indent=2) + "\n", encoding="utf-8")
    print(f"   {len(seeds['illicit'])} illicit + {len(hubs)} hubs + {len(down)} deep-downstream"
          f" + {len(up)} deep-upstream seeds -> {SEEDS_FILE}")
    print(f"   6-hop reach of deep seeds: {seeds['reach_6_hops']}")
    return seeds


# ---------------------------------------------------------------------------
# 3. Latency benchmark
# ---------------------------------------------------------------------------

def build_cells(seeds: dict, max_k: int) -> list[dict]:
    cells = []
    for group in ("illicit", "hubs", "deep_downstream", "deep_upstream"):
        for tx in seeds[group]:
            base = {"seed_group": group, "tx_id": tx}
            for q in ("Q01_lookup", "Q02_incoming", "Q03_outgoing", "SJ2_selfjoin", "SJ3_selfjoin"):
                cells.append({**base, "query": q, "params": {"tx_id": tx}, "k": ""})
            for q in ("Q05_upstream", "Q06_downstream"):
                for k in range(1, max_k + 1):
                    cells.append({**base, "query": q, "params": {"tx_id": tx, "k": k}, "k": k})
    for q in ("Q07_fan_in", "Q08_fan_out"):
        for d in (5, 10, 20):
            cells.append({"seed_group": "global", "tx_id": "", "query": q,
                          "params": {"min_degree": d}, "k": "", "min_degree": d})
    return cells


def measure(fn, warmup: int, repeats: int, on_result=None):
    """Measure executions; inspect results outside the timed interval."""
    if warmup < 0 or repeats < 1:
        raise ValueError("warmup must be >= 0 and repeats must be >= 1")

    for _ in range(warmup):
        fn()

    times, last, server = [], None, []

    for _ in range(repeats):
        t0 = time.perf_counter()
        out = fn()
        elapsed_ms = (time.perf_counter() - t0) * 1000

        times.append(elapsed_ms)
        last = out

        if isinstance(out, tuple):
            server.append(out[1])

        if on_result is not None:
            on_result(out)

    return times, last, server


def run_benchmark(sy: Systems, cells, warmup, repeats, raw_path: Path) -> list[dict]:
    """Benchmark equivalent queries, verifying every measured result."""
    print(
        f"\\n[3/5] Latency benchmark: "
        f"{len(cells)} cells x 2 systems x {repeats} runs ..."
    )

    if repeats < 1:
        raise ValueError("repeats must be >= 1")

    rows = []

    with raw_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "system", "query", "seed_group", "tx_id", "k",
            "min_degree", "run_no", "client_ms", "server_ms",
            "rows", "result_sha256",
        ])

        for i, cell in enumerate(cells, 1):
            name = cell["query"]
            params = cell["params"]
            results = {}

            order = (
                ("postgres", "neo4j")
                if i % 2
                else ("neo4j", "postgres")
            )

            for system in order:
                measured_results = []

                def record_result(out):
                    query_rows = out if system == "postgres" else out[0]
                    measured_results.append(canonical_hash(query_rows))

                try:
                    if system == "postgres":
                        times, _, server = measure(
                            lambda: sy.run_sql(name, params),
                            warmup,
                            repeats,
                            on_result=record_result,
                        )
                        server = [""] * len(times)
                    else:
                        times, _, server = measure(
                            lambda: sy.run_cypher(name, params),
                            warmup,
                            repeats,
                            on_result=record_result,
                        )
                except Exception as exc:
                    raise RuntimeError(
                        f"Benchmark query failed: {system}, "
                        f"{name}, params={params}"
                    ) from exc

                if len(measured_results) != repeats:
                    raise RuntimeError(
                        f"Missing measured results for {system} {name}"
                    )

                for run_no, (t, s, (n, h)) in enumerate(
                    zip(times, server, measured_results),
                    1,
                ):
                    writer.writerow([
                        system,
                        name,
                        cell["seed_group"],
                        cell["tx_id"],
                        cell["k"],
                        cell.get("min_degree", ""),
                        run_no,
                        round(t, 4),
                        s,
                        n,
                        h,
                    ])

                unique_results = set(measured_results)

                if len(unique_results) != 1:
                    raise RuntimeError(
                        f"Inconsistent results across measured runs: "
                        f"{system}, {name}, params={params}"
                    )

                n, h = measured_results[0]
                results[system] = (times, n, h)

            pg_result = results["postgres"][1:]
            neo_result = results["neo4j"][1:]

            if pg_result != neo_result:
                raise RuntimeError(
                    f"SQL/Cypher result mismatch: "
                    f"{name}, params={params}"
                )

            for system, (times, n, h) in results.items():
                rows.append({
                    "system": system,
                    "query": name,
                    "seed_group": cell["seed_group"],
                    "tx_id": cell["tx_id"],
                    "k": cell["k"],
                    "min_degree": cell.get("min_degree", ""),
                    "rows": n,
                    "median_ms": round(statistics.median(times), 4),
                    "p95_ms": round(
                        sorted(times)[int(0.95 * (len(times) - 1))],
                        4,
                    ),
                    "results_identical": True,
                })

            if i % 25 == 0 or i == len(cells):
                print(f"   {i}/{len(cells)} cells verified")

    return rows


def summarize(cell_rows: list[dict], path: Path) -> list[dict]:
    groups = {}
    for r in cell_rows:
        if not r["results_identical"] or r["median_ms"] is None:
            continue
        key = (r["query"], r["k"], r["min_degree"], r["system"])
        groups.setdefault(key, []).append(r)
    summary = []
    def order(item):
        query, k, d, system = item[0]
        return (query, int(k or 0), int(d or 0), system)

    for (query, k, d, system), items in sorted(groups.items(), key=order):
        summary.append({
            "query": query, "k": k, "min_degree": d, "system": system, "cells": len(items),
            "median_of_medians_ms": round(statistics.median(i["median_ms"] for i in items), 4),
            "median_rows": statistics.median(i["rows"] for i in items),
        })
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    return summary


# ---------------------------------------------------------------------------
# 4. Experiment E1 and 5. plans
# ---------------------------------------------------------------------------

def experiment_e1(sy: Systems, seeds, warmup, repeats) -> list[dict]:
    print("\n[4/5] Experiment E1: PostgreSQL upstream tracing with vs without idx_tx_flow_dst_src ...")
    out = []
    tx_list = seeds["illicit"][:5]
    try:
        for state in ("with_index", "without_index"):
            if state == "without_index":
                sy.pg.execute("DROP INDEX IF EXISTS idx_tx_flow_dst_src")
                sy.pg.execute("ANALYZE tx_flow")
            for k in (1, 3, 6):
                meds = []
                for tx in tx_list:
                    params = {"tx_id": tx, "k": k}
                    times, _, _ = measure(lambda: sy.run_sql("Q05_upstream", params), warmup, repeats)
                    meds.append(statistics.median(times))
                plan = explain(sy, "Q05_upstream", {"tx_id": tx_list[0], "k": k})
                out.append({"state": state, "k": k, "seeds": len(tx_list),
                            "median_of_medians_ms": round(statistics.median(meds), 4),
                            "plan_scans": plan["scans"], "shared_blocks": plan["blocks"]})
                print(f"   {state:<14} k={k}: {out[-1]['median_of_medians_ms']} ms  {plan['scans']}")
                (RESULTS_DIR / "plans" / f"pg_Q05_k{k}_{state}.txt").write_text(plan["text"], encoding="utf-8")
    finally:
        sy.pg.execute("CREATE INDEX IF NOT EXISTS idx_tx_flow_dst_src ON tx_flow (dst_tx_id, src_tx_id)")
        sy.pg.execute("ANALYZE tx_flow")
    return out


def explain(sy: Systems, name, params) -> dict:
    with sy.pg.cursor() as cur:
        cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + SQL[name], params)
        text = "\n".join(r[0] for r in cur.fetchall())
    scans = sorted({w for w in ("Index Only Scan", "Index Scan", "Seq Scan", "Bitmap Heap Scan")
                    if w in text})
    blocks = sum(int(part.split("=")[1]) for line in text.splitlines()
                 if "Buffers: shared" in line
                 for part in line.split() if part.startswith(("hit=", "read=")))
    return {"text": text, "scans": scans, "blocks": blocks}


def save_plans(sy: Systems, seeds) -> None:
    print("\n[5/5] Saving execution plans ...")
    tx = seeds["illicit"][0]
    for name, params in [("Q01_lookup", {"tx_id": tx}),
                         ("Q06_downstream", {"tx_id": tx, "k": 3}),
                         ("SJ3_selfjoin", {"tx_id": tx}),
                         ("Q07_fan_in", {"min_degree": 5})]:
        plan = explain(sy, name, params)
        (RESULTS_DIR / "plans" / f"pg_{name}.txt").write_text(plan["text"], encoding="utf-8")
        with sy.driver.session(database=sy.database) as s:
            result = s.run("PROFILE " + sy.cypher_text(name, params),
                           {p: v for p, v in params.items() if p != "k"})
            list(result)
            profile = result.consume().profile
        (RESULTS_DIR / "plans" / f"neo4j_{name}.json").write_text(
            json.dumps(profile, indent=2, default=str), encoding="utf-8")
        print(f"   {name}: saved PostgreSQL EXPLAIN + Neo4j PROFILE")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-k", type=int, default=3)
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("--seeds", type=int, default=10, help="number of illicit seeds")
    ap.add_argument("--hubs", type=int, default=5)
    args = ap.parse_args()
    if not 1 <= args.max_k <= MAX_ALLOWED_K:
        raise SystemExit("--max-k must be between 1 and 6")

    load_dotenv(dotenv_path=".env")
    (RESULTS_DIR / "raw").mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "plans").mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    sy = Systems()
    try:
        with sy.pg.cursor() as cur:
            cur.execute("SELECT version()")
            pg_version = cur.fetchone()[0]
        try:
            neo_version = sy.driver.get_server_info().agent
        except Exception:
            neo_version = "unknown"

        data_report = check_data_equivalence(sy)
        seeds = select_seeds(sy, args.seeds, args.hubs)
        cells = build_cells(seeds, args.max_k)
        cell_rows = run_benchmark(sy, cells, args.warmup, args.repeats,
                                  RESULTS_DIR / "raw" / f"runs_{stamp}.csv")
        summary = summarize(cell_rows, RESULTS_DIR / f"summary_{stamp}.csv")
        e1 = experiment_e1(sy, seeds, args.warmup, args.repeats)
        save_plans(sy, seeds)
    finally:
        sy.close()

    mismatched = sorted({(r["query"], r["k"]) for r in cell_rows if not r["results_identical"]},
                        key=str)
    report = {
        "generated_at": stamp,
        "environment": {"python": platform.python_version(), "os": platform.platform(),
                        "postgres": pg_version, "neo4j": neo_version},
        "parameters": vars(args),
        "data_equivalence": data_report,
        "cells": len(cells),
        "cells_with_identical_results": sum(1 for r in cell_rows if r["results_identical"]) // 2,
        "mismatched_query_k": mismatched,
        "summary": summary,
        "experiment_E1": e1,
    }
    out = RESULTS_DIR / f"benchmark_{stamp}.json"
    out.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")

    print("\n=== Summary (median of per-seed medians, ms) ===")
    by_key = {}
    for s in summary:
        by_key.setdefault((s["query"], s["k"], s["min_degree"]), {})[s["system"]] = s
    print(f"{'query':<16}{'k/d':>5}{'postgres':>12}{'neo4j':>12}{'rows':>8}")
    for (q, k, d), sysd in by_key.items():
        pg = sysd.get("postgres", {}).get("median_of_medians_ms", "-")
        neo = sysd.get("neo4j", {}).get("median_of_medians_ms", "-")
        rows = sysd.get("postgres", sysd.get("neo4j", {})).get("median_rows", "-")
        print(f"{q:<16}{str(k or d):>5}{str(pg):>12}{str(neo):>12}{str(rows):>8}")
    print(f"\nCells with identical SQL/Cypher results: {report['cells_with_identical_results']}/{len(cells)}")
    if mismatched:
        print(f"Mismatched (excluded from summary): {mismatched}")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()

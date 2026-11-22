"""Tables and charts from a ChainTrace benchmark run (Option C).

Reads the raw per-run CSV of a benchmark (benchmarks/results/raw/runs_<stamp>.csv)
and produces:
  - depth charts (Q05 upstream, Q06 downstream) for the "deep" seeds, with
    Neo4j client time AND Neo4j server time, so driver/network overhead is visible
  - lookups / 1-hop / fixed-depth self-join chart (all seeds)
  - fan-in / fan-out chart
  - E1 index experiment chart
  - ingestion chart (optional, needs --neo4j-load)
  - a Markdown file with all tables for the report

Usage:
    python -m src.sql_comparison.plot_benchmark --neo4j-load 48.189
    python -m src.sql_comparison.plot_benchmark --report benchmarks/results/benchmark_<stamp>.json
"""

import argparse
import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS_DIR = Path("benchmarks/results")
FIG_DIR = Path("docs/figures")
PG, NEO = "postgres", "neo4j"
COLORS = {PG: "#336791", NEO: "#018BFF", "neo4j_server": "#7FB8FF"}


def latest_report() -> Path:
    files = sorted(RESULTS_DIR.glob("benchmark_*.json"))
    if not files:
        raise SystemExit("No benchmark_*.json found. Run the benchmark first.")
    return files[-1]


def load_cells(raw_csv: Path) -> pd.DataFrame:
    """One row per (system, query, seed, k, min_degree) with median times."""
    df = pd.read_csv(raw_csv)
    df = df[~df["result_sha256"].astype(str).str.startswith("ERROR")]
    keys = ["system", "query", "seed_group", "tx_id", "k", "min_degree"]
    df[["tx_id", "k", "min_degree"]] = df[["tx_id", "k", "min_degree"]].fillna(-1)
    cells = (df.groupby(keys)
               .agg(client_ms=("client_ms", "median"),
                    server_ms=("server_ms", "median"),
                    rows=("rows", "first"))
               .reset_index())
    return cells


def agg(cells: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    return (cells.groupby(by)
                 .agg(client_ms=("client_ms", "median"),
                      server_ms=("server_ms", "median"),
                      rows=("rows", "median"),
                      seeds=("tx_id", "nunique"))
                 .reset_index())


def depth_table(cells, query, group) -> pd.DataFrame:
    sub = cells[(cells["query"] == query) & (cells["seed_group"] == group)]
    t = agg(sub, ["k", "system"])
    wide = t.pivot(index="k", columns="system", values="client_ms")
    wide["neo4j_server"] = t[t["system"] == NEO].set_index("k")["server_ms"]
    wide["rows"] = t[t["system"] == PG].set_index("k")["rows"]
    wide.index = wide.index.astype(int)
    return wide.sort_index()


def chart_depth(wide: pd.DataFrame, title: str, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(wide.index, wide[PG], marker="o", color=COLORS[PG],
            label="PostgreSQL — client time (WITH RECURSIVE)")
    ax.plot(wide.index, wide[NEO], marker="o", color=COLORS[NEO],
            label="Neo4j — client time (Cypher *1..k)")
    ax.plot(wide.index, wide["neo4j_server"], marker="s", linestyle="--",
            color=COLORS["neo4j_server"], label="Neo4j — server time only")
    for k, rows in wide["rows"].items():
        ax.annotate(f"{int(rows)} rows", (k, wide.loc[k, [PG, NEO]].max()),
                    textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ax.set_yscale("log")
    ax.set_xlabel("Traversal depth k (hops)")
    ax.set_ylabel("Median latency (ms, log scale)")
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def bar_chart(labels, series: dict, title, ylabel, path, colors=None):
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    n = len(series)
    width = 0.8 / n
    for i, (name, vals) in enumerate(series.items()):
        xs = [x + (i - (n - 1) / 2) * width for x in range(len(labels))]
        bars = ax.bar(xs, vals, width, label=name, color=(colors or {}).get(name))
        ax.bar_label(bars, fmt="%.1f", fontsize=7)
    ax.set_xticks(range(len(labels)), labels, rotation=10)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def md(df: pd.DataFrame, floatfmt="{:.3f}") -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False, name=None):
        cells = [floatfmt.format(v) if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--neo4j-load", type=float, default=None,
                    help="Neo4j ingestion time (s) measured on the same machine")
    args = ap.parse_args()

    report_path = args.report or latest_report()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    stamp = report["generated_at"]
    raw_csv = RESULTS_DIR / "raw" / f"runs_{stamp}.csv"
    if not raw_csv.exists():
        raise SystemExit(f"Raw CSV not found: {raw_csv}")
    cells = load_cells(raw_csv)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sections = [f"# Benchmark results — run {stamp}", "",
                f"Environment: {report['environment']}", "",
                f"Parameters: {report['parameters']}", "",
                f"Cells with identical SQL/Cypher results: "
                f"{report['cells_with_identical_results']}/{report['cells']}", ""]

    # 1. depth charts on deep seeds
    for query, group, title, fname in [
        ("Q06_downstream", "deep_downstream", "Downstream tracing (Q06) — 5 deepest seeds",
         "bench_q06_downstream_vs_k.png"),
        ("Q05_upstream", "deep_upstream", "Upstream tracing (Q05) — 5 deepest seeds",
         "bench_q05_upstream_vs_k.png"),
    ]:
        wide = depth_table(cells, query, group)
        chart_depth(wide, title, FIG_DIR / fname)
        out = wide.reset_index().rename(columns={
            PG: "postgres_ms", NEO: "neo4j_client_ms", "neo4j_server": "neo4j_server_ms",
            "rows": "median_rows"})
        out["pg_over_neo4j_client"] = out["postgres_ms"] / out["neo4j_client_ms"]
        out["k"] = out["k"].astype(int)
        out["median_rows"] = out["median_rows"].round().astype(int)
        out = out[["k", "median_rows", "postgres_ms", "neo4j_client_ms",
                   "neo4j_server_ms", "pg_over_neo4j_client"]]
        sections += [f"## {title}", "", md(out), ""]

    # 2. fixed queries, all seeds
    fixed = ["Q01_lookup", "Q02_incoming", "Q03_outgoing", "SJ2_selfjoin", "SJ3_selfjoin"]
    t = agg(cells[cells["query"].isin(fixed)], ["query", "system"])
    pg_vals = [t[(t["query"] == q) & (t["system"] == PG)]["client_ms"].iloc[0] for q in fixed]
    neo_vals = [t[(t["query"] == q) & (t["system"] == NEO)]["client_ms"].iloc[0] for q in fixed]
    neo_srv = [t[(t["query"] == q) & (t["system"] == NEO)]["server_ms"].iloc[0] for q in fixed]
    bar_chart(fixed, {"PostgreSQL (client)": pg_vals, "Neo4j (client)": neo_vals,
                      "Neo4j (server only)": neo_srv},
              "Lookups, 1-hop neighbours and fixed-depth self-joins (all 25 seeds)",
              "Median latency (ms)", FIG_DIR / "bench_fixed_queries.png",
              {"PostgreSQL (client)": COLORS[PG], "Neo4j (client)": COLORS[NEO],
               "Neo4j (server only)": COLORS["neo4j_server"]})
    fixed_tbl = pd.DataFrame({"query": fixed, "postgres_ms": pg_vals,
                              "neo4j_client_ms": neo_vals, "neo4j_server_ms": neo_srv})
    fixed_tbl["neo4j_driver_overhead_ms"] = fixed_tbl["neo4j_client_ms"] - fixed_tbl["neo4j_server_ms"]
    sections += ["## Lookups, 1-hop and fixed-depth self-joins (all seeds)", "", md(fixed_tbl), ""]

    # 3. fan-in / fan-out
    fan = cells[cells["query"].isin(["Q07_fan_in", "Q08_fan_out"])]
    ft = agg(fan, ["query", "min_degree", "system"])
    labels, pgv, neov, neos = [], [], [], []
    for (q, d), g in ft.groupby(["query", "min_degree"]):
        labels.append(f"{q.split('_', 1)[1]} >= {int(d)}")
        pgv.append(g[g["system"] == PG]["client_ms"].iloc[0])
        neov.append(g[g["system"] == NEO]["client_ms"].iloc[0])
        neos.append(g[g["system"] == NEO]["server_ms"].iloc[0])
    bar_chart(labels, {"PostgreSQL (client)": pgv, "Neo4j (client)": neov,
                       "Neo4j (server only)": neos},
              "Global fan-in / fan-out aggregation (LIMIT 100)", "Median latency (ms)",
              FIG_DIR / "bench_fan_in_out.png",
              {"PostgreSQL (client)": COLORS[PG], "Neo4j (client)": COLORS[NEO],
               "Neo4j (server only)": COLORS["neo4j_server"]})
    sections += ["## Fan-in / fan-out", "",
                 md(pd.DataFrame({"query": labels, "postgres_ms": pgv,
                                  "neo4j_client_ms": neov, "neo4j_server_ms": neos})), ""]

    # 4. E1
    e1 = pd.DataFrame(report["experiment_E1"])
    ks = sorted(e1["k"].unique())
    bar_chart([f"k = {k}" for k in ks],
              {s.replace("_", " "): [e1[(e1["k"] == k) & (e1["state"] == s)]["median_of_medians_ms"].iloc[0]
                                     for k in ks] for s in ("with_index", "without_index")},
              "E1 — PostgreSQL upstream tracing, with vs without idx_tx_flow_dst_src",
              "Median latency (ms)", FIG_DIR / "bench_e1_index.png",
              {"with index": "#2E8B57", "without index": "#C0392B"})
    sections += ["## Experiment E1 — incoming-flow index", "",
                 md(e1[["state", "k", "median_of_medians_ms", "plan_scans", "shared_blocks"]]), ""]

    # 5. ingestion
    ingestion = Path("docs/evidence/postgres-ingestion-results.json")
    if args.neo4j_load and ingestion.exists():
        pg_load = json.loads(ingestion.read_text(encoding="utf-8"))["timings_seconds"]["total"]
        bar_chart(["Time steps 1-10"], {"PostgreSQL (COPY)": [pg_load],
                                        "Neo4j (batched MERGE)": [args.neo4j_load]},
                  "Ingestion time on the same machine", "Seconds",
                  FIG_DIR / "bench_ingestion.png",
                  {"PostgreSQL (COPY)": COLORS[PG], "Neo4j (batched MERGE)": COLORS[NEO]})
        sections += ["## Ingestion (same machine)", "",
                     f"| System | Seconds |\n|---|---:|\n| PostgreSQL (COPY) | {pg_load} |\n"
                     f"| Neo4j (batched MERGE) | {args.neo4j_load} |", ""]

    out = RESULTS_DIR / f"benchmark_{stamp}_tables.md"
    out.write_text("\n".join(sections) + "\n", encoding="utf-8")
    print("\n".join(sections))
    print(f"\nCharts: {FIG_DIR}/bench_*.png\nTables: {out}")


if __name__ == "__main__":
    main()

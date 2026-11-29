# ChainTrace — Live Neo4j Demonstration Runbook

**Project:** Bitcoin Transaction Graph: Tracing Illicit Funds  
**Purpose:** A repeatable, read-only demonstration for the professor  
**Validated setup:** ChainTrace on Neo4j `2026.10.1`, local Docker, development subset (Elliptic time steps 1–10)  
**Demo length:** Approximately 3–4 minutes, with additional checks before presenting  
**Status:** The database counts, transaction chain, fan-in/fan-out examples, uniqueness constraint, and index-seek plan were confirmed in the rehearsal.

> **Safety:** All demo Cypher statements in this document are read-only. **Do not** rerun ingestion, clear the graph, delete Docker volumes, or reset the database as part of the demo. Do not show or share the Neo4j password.

---

## 0. Know which database to open

Two Neo4j containers may be running on the Mac:

| Container | Browser URL | Purpose |
|---|---|---|
| `chaintrace-neo4j` | <http://localhost:7474> | **Use this for ChainTrace** |
| `neo4j-tp6` | <http://localhost:7476> | Separate NoSQL lab — **do not use** |

ChainTrace Bolt port: `localhost:7687`. The separate TP6 Bolt port is `localhost:7689`.

If needed, open the ChainTrace project in Terminal:

```bash
cd ~/Documents/UIR/ChainTrace
```

### Before presenting — read-only environment check

```bash
echo '=== GIT BRANCH ==='
git status -sb

echo '=== DOCKER ==='
docker info --format 'Docker daemon: running' 2>&1

echo '=== CONTAINERS ==='
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'

echo '=== CHAINTRACE COMPOSE SERVICES ==='
docker compose ps -a
```

Expected: Docker is running, and `chaintrace-neo4j` is running with Browser port **7474**. `chaintrace-postgres` was also running during rehearsal, although PostgreSQL is not needed for these Neo4j-only queries.

**Do not mistake `neo4j-tp6` for ChainTrace.**

### Login

1. Open <http://localhost:7474> in a browser.
2. Sign in with username `neo4j` and the existing ChainTrace password.
3. The password is typically configured in the project's `.env` file as `NEO4J_PASSWORD`. View it locally if necessary, but never paste it into presentation slides, recordings, screenshots, or chat.
4. Make sure you are connected to the normal ChainTrace database (typically `neo4j`).

To inspect `.env` locally without displaying the password in the terminal output:

```bash
cd ~/Documents/UIR/ChainTrace
nano .env
```

Exit Nano with **Ctrl+X**. Do not modify the file unless genuinely needed.

---

## 1. Pre-demo integrity checks — run before going onstage

In **Neo4j Browser at port 7474**, paste each query separately and click **Run**.

### 1A. Count transaction nodes

```cypher
MATCH (t:Transaction)
RETURN count(t) AS transactions;
```

**Verified expected result:** `58097`.

### 1B. Count directed relationships

```cypher
MATCH (:Transaction)-[r:FLOW_TO]->(:Transaction)
RETURN count(r) AS relationships;
```

**Verified expected result:** `71732`.

### 1C. Verify classification distribution

```cypher
MATCH (t:Transaction)
RETURN t.classification AS classification,
       count(t) AS total
ORDER BY classification;
```

| Classification | Verified count |
|---|---:|
| `illicit` | 524 |
| `licit` | 11,944 |
| `unknown` | 45,629 |
| **Total** | **58,097** |

**Important interpretation:** `unknown` is an unlabeled classification, **not** a verdict that the transaction is innocent or illicit. The graph represents a *development subset* (time steps 1–10), not all 49 steps of the Elliptic source dataset.

If counts do not match, stop and check which container/database you selected; **do not reimport or reset anything**.

---

## 2. The actual 3–4 minute live demo

The sequence below prioritizes the most visually and technically convincing results. Have Neo4j Browser open and authenticated **before** the demonstration begins.

### 0:00–0:40 — Show that the imported graph is real

Run the node and edge counts from **1A** and **1B** (classification count from **1C** if time allows).

**Say:**

> “We imported and validated the Elliptic development subset in Neo4j: 58,097 transaction nodes and 71,732 directed `FLOW_TO` relationships. Each transaction has an identifier, classification, time step, and 165 anonymized numeric features. These counts were checked against the preprocessing output.”

### 0:40–1:40 — Visualize a confirmed two-hop transaction chain

```cypher
MATCH p =
  (a:Transaction {tx_id: 34507328})
  -[:FLOW_TO]->
  (b:Transaction)
  -[:FLOW_TO]->
  (c:Transaction {tx_id: 43478842})
RETURN
  a.tx_id AS source,
  b.tx_id AS intermediary,
  c.tx_id AS destination,
  a.classification AS source_class,
  b.classification AS intermediary_class,
  c.classification AS destination_class,
  p;
```

**Verified path:**

```text
34507328  --FLOW_TO-->  16134  --FLOW_TO-->  43478842
 unknown                 unknown                 licit
```

1. Click **Graph** in the query result to show the connected nodes and arrows.
2. Point out the arrow direction: it follows the Elliptic transaction-to-transaction edge list.
3. Briefly distinguish *graph connectivity* from claims about ownership or criminal activity.

**Say:**

> “This is an actual two-hop path from our validated subset. Neo4j makes it easy to describe a chain of directed relationships in Cypher. These source labels and links do not reveal transferred amounts, wallet ownership, or prove that a particular transaction is criminal.”

### 1:40–2:40 — Show fan-in and fan-out

**Fan-in: incoming edges per destination transaction**

```cypher
MATCH (source:Transaction)-[:FLOW_TO]->(target:Transaction)
WITH target, count(source) AS fan_in
ORDER BY fan_in DESC
LIMIT 5
RETURN target.tx_id AS transaction_id,
       target.classification AS classification,
       fan_in;
```

**Verified leading example:** `tx_id = 43388675`, `fan_in = 284`.

**Fan-out: outgoing edges per source transaction**

```cypher
MATCH (source:Transaction)-[:FLOW_TO]->(target:Transaction)
WITH source, count(target) AS fan_out
ORDER BY fan_out DESC
LIMIT 5
RETURN source.tx_id AS transaction_id,
       source.classification AS classification,
       fan_out;
```

**Verified leading example:** `tx_id = 89273`, `fan_out = 288`.

**Say:**

> “Fan-in measures how many relationships converge on one transaction, while fan-out measures how many branch outward. Here the maximum recorded examples are 284 incoming and 288 outgoing links. These patterns help prioritize investigation, but they are not themselves evidence of illicit behavior.”

### 2:40–3:30 — Demonstrate schema integrity and actual indexing

**Inspect the uniqueness constraint:**

```cypher
SHOW CONSTRAINTS
YIELD name, type, labelsOrTypes, properties
WHERE 'Transaction' IN labelsOrTypes
RETURN name, type, properties;
```

**Verified expectation:** uniqueness constraint for `Transaction.tx_id`, named `transaction_id_unique` in project documentation.

**Inspect the actual execution plan:**

```cypher
PROFILE
MATCH (t:Transaction {tx_id: 34507328})
RETURN t.tx_id AS transaction_id,
       t.classification AS classification,
       t.time_step AS time_step;
```

1. Switch to the **Profile / execution plan** view in Neo4j Browser.
2. Locate **`NodeUniqueIndexSeek`** (verified during rehearsal).
3. Explain the distinction between an indexed lookup and scanning every node.

**Say:**

> “We enforce a uniqueness constraint on `Transaction.tx_id`. The `PROFILE` execution plan shows `NodeUniqueIndexSeek`, meaning Neo4j can locate this identifier through the supporting index instead of scanning the entire transaction population. This validates an important modeling and indexing choice.”

**Closing line:**

> “The live demo shows a reproducible graph, directed transaction tracing, structural investigation, and index-backed lookup. Our report also compares selected equivalent queries against PostgreSQL using recorded benchmarks; we don't claim Neo4j is universally faster.”

---

## 3. Quick query checklist to rehearse

- [ ] Open `http://localhost:7474` (not `7476`).
- [ ] Confirm `chaintrace-neo4j` is running.
- [ ] Node count = **58,097**.
- [ ] Edge count = **71,732**.
- [ ] Class distribution = **524 illicit / 11,944 licit / 45,629 unknown**.
- [ ] Two-hop path = **34507328 → 16134 → 43478842**.
- [ ] Set result view to **Graph** for the path.
- [ ] Fan-in example = **43388675: 284**.
- [ ] Fan-out example = **89273: 288**.
- [ ] Uniqueness constraint exists on `Transaction.tx_id`.
- [ ] `PROFILE` shows **`NodeUniqueIndexSeek`**.
- [ ] Avoid describing network patterns as proof of illegal conduct.

---

## 4. Fallback and troubleshooting

### Browser does not connect

- Double-check the address **<http://localhost:7474>**.
- Confirm Docker Desktop is running.
- Run `docker ps` to check that **`chaintrace-neo4j`**, not just `neo4j-tp6`, is up.
- Check whether the browser is signed in to the expected database.
- Do not reset volumes, alter credentials, or restart containers casually during the presentation.

### Counts are wrong or a query returns no results

- Recheck that you are in the ChainTrace database at port **7474**.
- Verify the database selection before changing queries.
- Do not claim a live result you did not observe and do not attempt a destructive repair.
- Switch to the prerecorded demonstration if the environment cannot be restored safely.

### Query returns a table instead of a graph

- For the **two-hop path query**, click the Neo4j Browser **Graph** tab. The query explicitly returns `p` so Neo4j Browser can render the path.
- Fan-in/fan-out and integrity checks are meant to be shown as tables.

### `PROFILE` shows a different plan

- Execution-plan details can vary by Neo4j version and optimizer state. Explain the operators actually visible rather than claiming a specific operator if it is absent.
- The uniqueness constraint and associated index can be inspected separately with `SHOW CONSTRAINTS`.

### Prepare a fallback recording

1. Before presentation day, open Neo4j Browser and verify the five demonstration sections.
2. On macOS, press **Cmd + Shift + 5** and choose **Record Selected Portion** (or the whole screen).
3. Record the node counts, the Graph view of the two-hop path, fan-in/fan-out tables, and the `PROFILE` plan.
4. Make sure passwords, `.env`, unrelated windows, and private information are **not visible**.
5. Save locally as, for example, `ChainTrace_Live_Demo_Backup.mov`. Check that it plays with no internet connection.
6. Bring both the presentation and recording to the classroom. The recording is a fallback, not a substitute for the real observed results.

---

## 5. Professor-style oral questions — short answers

**Why Neo4j?** The data and workload are naturally graph-shaped: transactions are nodes, directed transfers/links are edges, and investigation requires bounded traversal plus centrality/community analysis. PostgreSQL provides a meaningful relational comparison, and it was faster for certain measured client-latency queries; Neo4j was not chosen on an unverified universal-speed claim.

**Why only 58,097 transactions?** The validated time-step 1–10 development subset allowed practical local ingestion, detailed validation, repeatable experimentation, and SQL/Neo4j comparison on student hardware. It is **not** statistically representative of the full 203,769-transaction dataset.

**What does `FLOW_TO` mean?** It represents a directed link from the Elliptic source edge list. It does **not** by itself supply transferred value, address ownership, or real-world identity.

**What does fan-in/out tell you?** Structural convergence or branching in the directed graph; not proof of money laundering.

**What is the purpose of the uniqueness constraint?** Ensure one node per `tx_id` and enable indexed lookup, observable in `PROFILE` as an index-seek operator.

**What is the meaning of `unknown`?** Classification unavailable in the source dataset; not a binary decision that a transaction is legal or illegal.

**Did you prove that Neo4j is faster than PostgreSQL?** No. Recorded benchmarks compared equivalent queries using controlled inputs and disclosed metrics. The results are workload-, configuration-, cache-, and hardware-dependent.

**How do you know the graph was imported correctly?** Preprocessing validation, recorded ingestion counts, uniqueness and relationship checks, feature-array and time-step checks, automated tests, and independent review.

---

## 6. Post-demo rules

- Demo activities should remain read-only.
- Do **not** run `docker compose down -v`, `DROP`, `DETACH DELETE`, or ingestion commands as part of rehearsal.
- Do **not** reveal `.env` contents or store passwords in screenshots.
- Existing local backups and untracked presentation drafts should remain untouched.
- The ten-chapter report is merged into `main`; demo rehearsal requires no new Git commits unless you intentionally add this runbook later.

**Final presenter reminder:** Show observed evidence, separate structural patterns from criminal attribution, and use the exact verified demo queries above.

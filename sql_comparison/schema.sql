-- ChainTrace — PostgreSQL relational model 
-- Mirrors the Neo4j model: (:Transaction)-[:FLOW_TO]->(:Transaction)

CREATE TABLE IF NOT EXISTS transactions (
    tx_id          BIGINT PRIMARY KEY,
    classification TEXT NOT NULL
                   CHECK (classification IN ('illicit','licit','unknown')),
    time_step      SMALLINT NOT NULL CHECK (time_step BETWEEN 1 AND 49),
    features       DOUBLE PRECISION[] NOT NULL
                   CHECK (cardinality(features) = 165)
);

CREATE TABLE IF NOT EXISTS tx_flow (
    src_tx_id BIGINT NOT NULL REFERENCES transactions (tx_id),
    dst_tx_id BIGINT NOT NULL REFERENCES transactions (tx_id),
    PRIMARY KEY (src_tx_id, dst_tx_id),
    CHECK (src_tx_id <> dst_tx_id)
);

-- incoming flows: Q02, Q05, fan-in Q07
CREATE INDEX IF NOT EXISTS idx_tx_flow_dst_src ON tx_flow (dst_tx_id, src_tx_id);
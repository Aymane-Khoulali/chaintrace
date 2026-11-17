-- ChainTrace — synthetic validation graph (same fixture as docs/cypher-query-design.md §11)
-- 16 transactions, 15 directed FLOW_TO relationships, negative ids (never real Elliptic ids).
-- Neo4j stores features = [] for this fixture; PostgreSQL requires 165 values,
-- so we store 165 zeros (features are not used by any compared query).
-- Re-runnable: existing rows are kept (ON CONFLICT DO NOTHING).

INSERT INTO transactions (tx_id, classification, time_step, features)
SELECT v.tx_id, v.classification, v.time_step, array_fill(0.0::float8, ARRAY[165])
FROM (VALUES
    (-900001, 'licit',   1), (-900002, 'unknown', 1), (-900003, 'illicit', 1),
    (-900004, 'licit',   2), (-900005, 'unknown', 2), (-900006, 'licit',   2),
    (-900007, 'illicit', 2), (-900008, 'licit',   1), (-900009, 'unknown', 2),
    (-900010, 'illicit', 3), (-900011, 'licit',   1), (-900012, 'licit',   1),
    (-900013, 'illicit', 2), (-900014, 'unknown', 2), (-900015, 'licit',   2),
    (-900016, 'illicit', 3)
) AS v (tx_id, classification, time_step)
ON CONFLICT (tx_id) DO NOTHING;

INSERT INTO tx_flow (src_tx_id, dst_tx_id) VALUES
    (-900001, -900004), (-900002, -900004), (-900003, -900004),   -- fan-in on -900004
    (-900004, -900005), (-900004, -900006), (-900004, -900007),   -- fan-out from -900004
    (-900008, -900009), (-900009, -900010),                       -- chain
    (-900011, -900012), (-900012, -900013), (-900013, -900011),   -- cycle A
    (-900014, -900015), (-900015, -900016), (-900016, -900014),   -- cycle B
    (-900013, -900014)                                            -- bridge A -> B
ON CONFLICT DO NOTHING;

ANALYZE transactions;
ANALYZE tx_flow;

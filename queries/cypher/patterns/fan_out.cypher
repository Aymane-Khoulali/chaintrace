// Fan-out: find transactions with at least a given number
// of distinct outgoing neighbours.
//
// Parameters:
// $minOutDegree: minimum outgoing degree (example: 3)
// $limit: maximum number of returned transactions

MATCH (t:Transaction)
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, count(DISTINCT target) AS outDegree
WHERE outDegree >= $minOutDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    t.time_step AS timeStep,
    outDegree
ORDER BY outDegree DESC, txId ASC
LIMIT $limit;

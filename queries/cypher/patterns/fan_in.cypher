// Fan-in: find transactions with at least a given number
// of distinct incoming neighbours.
//
// Parameters:
// $minInDegree: minimum incoming degree (example: 3)
// $limit: maximum number of returned transactions

MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
WHERE inDegree >= $minInDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    t.time_step AS timeStep,
    inDegree
ORDER BY inDegree DESC, txId ASC
LIMIT $limit;

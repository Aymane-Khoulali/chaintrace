// Degree Centrality: incoming connections.
// Requires: chaintrace-directed projection.
// Parameter: $limit

CALL gds.degree.stream(
    'chaintrace-directed',
    { orientation: 'REVERSE' }
)
YIELD nodeId, score
WITH gds.util.asNode(nodeId) AS t, score
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    score AS inDegree
ORDER BY inDegree DESC, txId ASC
LIMIT $limit;

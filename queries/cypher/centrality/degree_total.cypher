// Total Degree Centrality: incoming plus outgoing connections.
// Requires: chaintrace-directed projection.
// Parameter: $limit

CALL gds.degree.stream(
    'chaintrace-directed',
    { orientation: 'UNDIRECTED' }
)
YIELD nodeId, score
WITH gds.util.asNode(nodeId) AS t, score
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    score AS totalDegree
ORDER BY totalDegree DESC, txId ASC
LIMIT $limit;

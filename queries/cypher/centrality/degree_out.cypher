// Degree Centrality: outgoing connections.
// Requires: chaintrace-directed projection.
// Parameter: $limit

CALL gds.degree.stream(
    'chaintrace-directed',
    { orientation: 'NATURAL' }
)
YIELD nodeId, score
WITH gds.util.asNode(nodeId) AS t, score
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    score AS outDegree
ORDER BY outDegree DESC, txId ASC
LIMIT $limit;

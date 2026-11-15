// Louvain community detection.
//
// Requires: chaintrace-undirected projection.
// Parameters are aligned with synthetic validation.
// Community IDs are algorithm-generated labels.

CALL gds.louvain.stream(
    'chaintrace-undirected',
    {
        maxLevels: 10,
        maxIterations: 10,
        concurrency: 1
    }
)
YIELD nodeId, communityId
RETURN
    gds.util.asNode(nodeId).tx_id AS txId,
    gds.util.asNode(nodeId).classification AS classification,
    communityId
ORDER BY communityId, txId;

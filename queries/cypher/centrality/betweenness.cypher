// Betweenness Centrality using Neo4j Graph Data Science.
//
// Requires: chaintrace-directed projection.
// Parameters:
// $samplingSize: number of source nodes to sample
// $samplingSeed: seed for reproducible sampling
// Concurrency is kept at 1 for conservative resource usage.

CALL gds.betweenness.stream(
    'chaintrace-directed',
    {
        samplingSize: $samplingSize,
        samplingSeed: $samplingSeed,
        concurrency: 1
    }
)
YIELD nodeId, score
WITH gds.util.asNode(nodeId) AS t, score
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    score AS betweenness
ORDER BY betweenness DESC, txId ASC;

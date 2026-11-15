// Create an undirected GDS projection for community detection.
//
// Uses the Transaction graph after Neo4j ingestion.
// The stored FLOW_TO relationships remain directed.
// Only this analytical projection ignores direction.

CALL gds.graph.project(
    'chaintrace-undirected',
    'Transaction',
    { FLOW_TO: { orientation: 'UNDIRECTED' } }
)
YIELD graphName, nodeCount, relationshipCount, projectMillis
RETURN
    graphName,
    nodeCount,
    relationshipCount,
    projectMillis;

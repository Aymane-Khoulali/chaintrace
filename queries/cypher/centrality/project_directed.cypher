// Create a directed GDS projection for graph analytics.
//
// Uses the real Transaction graph after Neo4j ingestion.
// FLOW_TO direction is preserved.

CALL gds.graph.project(
    'chaintrace-directed',
    'Transaction',
    { FLOW_TO: { orientation: 'NATURAL' } }
)
YIELD graphName, nodeCount, relationshipCount, projectMillis
RETURN
    graphName,
    nodeCount,
    relationshipCount,
    projectMillis;

// Classification distribution by Leiden community.
//
// Requires: chaintrace-undirected projection.
// Classification is NOT used as an algorithm input.
// Unknown transactions remain a separate category.

CALL gds.leiden.stream(
    'chaintrace-undirected',
    {
        gamma: 1.0,
        maxLevels: 10,
        concurrency: 1,
        randomSeed: 42
    }
)
YIELD nodeId, communityId
WITH communityId, gds.util.asNode(nodeId) AS t
RETURN
    communityId,
    count(*) AS totalTransactions,
    sum(CASE WHEN t.classification = 'licit' THEN 1 ELSE 0 END) AS licitCount,
    sum(CASE WHEN t.classification = 'illicit' THEN 1 ELSE 0 END) AS illicitCount,
    sum(CASE WHEN t.classification = 'unknown' THEN 1 ELSE 0 END) AS unknownCount
ORDER BY totalTransactions DESC, communityId;

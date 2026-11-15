// Start-anchored downstream investigation.
//
// Parameters:
// $startTxId: starting transaction ID
// $maxDepth: maximum path depth (1 to 6)
// $limit: maximum number of returned paths
//
// No endTxId is required.

MATCH p = (source:Transaction {tx_id: $startTxId})
          -[:FLOW_TO*1..6]->
          (target:Transaction)
WHERE length(p) <= $maxDepth
  AND all(n IN nodes(p)
          WHERE single(m IN nodes(p) WHERE m = n))
RETURN
    [n IN nodes(p) | n.tx_id] AS transactionChain,
    [n IN nodes(p) | n.classification] AS classifications,
    [n IN nodes(p) | n.time_step] AS timeSteps,
    length(p) AS hopCount
ORDER BY hopCount ASC, transactionChain ASC
LIMIT $limit;

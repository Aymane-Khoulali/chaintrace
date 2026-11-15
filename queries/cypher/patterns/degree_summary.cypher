 // Degree summary: calculate incoming, outgoing and total degree.
 // Parameters:
 // $minInDegree: minimum incoming degree
 // $minOutDegree: minimum outgoing degree
 // $limit: maximum returned transactions

MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, inDegree, count(DISTINCT target) AS outDegree
WHERE inDegree >= $minInDegree OR outDegree >= $minOutDegree
RETURN
    t.tx_id AS txId,
    t.classification AS classification,
    inDegree,
    outDegree,
    inDegree + outDegree AS totalDegree
ORDER BY totalDegree DESC, txId ASC
LIMIT $limit;

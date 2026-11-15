// Degree distribution: calculate incoming and outgoing degree statistics.
// Use these results to select thresholds after real dataset ingestion.

MATCH (t:Transaction)
OPTIONAL MATCH (source:Transaction)-[:FLOW_TO]->(t)
WITH t, count(DISTINCT source) AS inDegree
OPTIONAL MATCH (t)-[:FLOW_TO]->(target:Transaction)
WITH t, inDegree, count(DISTINCT target) AS outDegree
RETURN
    percentileCont(inDegree, 0.50) AS inP50,
    percentileCont(inDegree, 0.90) AS inP90,
    percentileCont(inDegree, 0.95) AS inP95,
    percentileCont(inDegree, 0.99) AS inP99,
    max(inDegree) AS maxInDegree,
    avg(inDegree) AS avgInDegree,
    percentileCont(outDegree, 0.50) AS outP50,
    percentileCont(outDegree, 0.90) AS outP90,
    percentileCont(outDegree, 0.95) AS outP95,
    percentileCont(outDegree, 0.99) AS outP99,
    max(outDegree) AS maxOutDegree,
    avg(outDegree) AS avgOutDegree;

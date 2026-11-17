-- ChainTrace — SQL validation on the synthetic graph (run after synthetic_graph.sql)
-- Each check compares rows and duplicate counts (both directions of EXCEPT ALL).
-- Expected values are derived from the fixture and from docs/cypher-query-design.md §11.

CREATE TEMP TABLE check_results (test TEXT, result TEXT);

-- Helper: compares two JSON arrays of rows (order-insensitive)
CREATE OR REPLACE FUNCTION pg_temp.same_rows(actual JSONB, expected JSONB) RETURNS TEXT AS $$
    SELECT CASE WHEN
        NOT EXISTS (SELECT jsonb_array_elements(COALESCE(actual,'[]'))  EXCEPT ALL SELECT jsonb_array_elements(expected))
    AND NOT EXISTS (SELECT jsonb_array_elements(expected) EXCEPT ALL SELECT jsonb_array_elements(COALESCE(actual,'[]')))
    THEN 'PASS' ELSE 'FAIL — got ' || COALESCE(actual::text, '[]') END
$$ LANGUAGE sql;

-- 0. Load counts
INSERT INTO check_results
SELECT '00 counts: 16 transactions, 15 relationships',
       CASE WHEN (SELECT count(*) FROM transactions WHERE tx_id BETWEEN -900016 AND -900001) = 16
             AND (SELECT count(*) FROM tx_flow WHERE src_tx_id BETWEEN -900016 AND -900001) = 15
            THEN 'PASS' ELSE 'FAIL' END;

-- Q01 lookup
INSERT INTO check_results
SELECT 'Q01 lookup -900010',
       pg_temp.same_rows(
         (SELECT jsonb_agg(jsonb_build_array(tx_id, classification, time_step))
          FROM transactions WHERE tx_id = -900010),
         '[[-900010, "illicit", 3]]');

-- Q02 incoming of -900004
INSERT INTO check_results
SELECT 'Q02 incoming -900004',
       pg_temp.same_rows(
         (SELECT jsonb_agg(f.src_tx_id) FROM tx_flow f WHERE f.dst_tx_id = -900004),
         '[-900001, -900002, -900003]');

-- Q03 outgoing of -900004
INSERT INTO check_results
SELECT 'Q03 outgoing -900004',
       pg_temp.same_rows(
         (SELECT jsonb_agg(f.dst_tx_id) FROM tx_flow f WHERE f.src_tx_id = -900004),
         '[-900005, -900006, -900007]');

-- Q06 downstream, recursive: [tx_id, min depth]
INSERT INTO check_results
SELECT 'Q06 downstream -900008 k=3 (matches Mohamed §8.1)',
       pg_temp.same_rows((
         WITH RECURSIVE reach (tx_id, depth) AS (
             SELECT dst_tx_id, 1 FROM tx_flow WHERE src_tx_id = -900008
           UNION
             SELECT f.dst_tx_id, r.depth + 1 FROM reach r
             JOIN tx_flow f ON f.src_tx_id = r.tx_id WHERE r.depth < 3)
         SELECT jsonb_agg(jsonb_build_array(tx_id, d)) FROM
           (SELECT tx_id, MIN(depth) d FROM reach WHERE tx_id <> -900008 GROUP BY tx_id) x),
         '[[-900009, 1], [-900010, 2]]');

INSERT INTO check_results
SELECT 'Q06 downstream -900011 k=3 (cycle: seed excluded)',
       pg_temp.same_rows((
         WITH RECURSIVE reach (tx_id, depth) AS (
             SELECT dst_tx_id, 1 FROM tx_flow WHERE src_tx_id = -900011
           UNION
             SELECT f.dst_tx_id, r.depth + 1 FROM reach r
             JOIN tx_flow f ON f.src_tx_id = r.tx_id WHERE r.depth < 3)
         SELECT jsonb_agg(jsonb_build_array(tx_id, d)) FROM
           (SELECT tx_id, MIN(depth) d FROM reach WHERE tx_id <> -900011 GROUP BY tx_id) x),
         '[[-900012, 1], [-900013, 2], [-900014, 3]]');

INSERT INTO check_results
SELECT 'Q06 downstream -900011 k=6',
       pg_temp.same_rows((
         WITH RECURSIVE reach (tx_id, depth) AS (
             SELECT dst_tx_id, 1 FROM tx_flow WHERE src_tx_id = -900011
           UNION
             SELECT f.dst_tx_id, r.depth + 1 FROM reach r
             JOIN tx_flow f ON f.src_tx_id = r.tx_id WHERE r.depth < 6)
         SELECT jsonb_agg(jsonb_build_array(tx_id, d)) FROM
           (SELECT tx_id, MIN(depth) d FROM reach WHERE tx_id <> -900011 GROUP BY tx_id) x),
         '[[-900012, 1], [-900013, 2], [-900014, 3], [-900015, 4], [-900016, 5]]');

-- Q05 upstream, recursive
INSERT INTO check_results
SELECT 'Q05 upstream -900004 k=2',
       pg_temp.same_rows((
         WITH RECURSIVE reach (tx_id, depth) AS (
             SELECT src_tx_id, 1 FROM tx_flow WHERE dst_tx_id = -900004
           UNION
             SELECT f.src_tx_id, r.depth + 1 FROM reach r
             JOIN tx_flow f ON f.dst_tx_id = r.tx_id WHERE r.depth < 2)
         SELECT jsonb_agg(jsonb_build_array(tx_id, d)) FROM
           (SELECT tx_id, MIN(depth) d FROM reach WHERE tx_id <> -900004 GROUP BY tx_id) x),
         '[[-900001, 1], [-900002, 1], [-900003, 1]]');

INSERT INTO check_results
SELECT 'Q05 upstream -900014 k=3 (cycle + bridge)',
       pg_temp.same_rows((
         WITH RECURSIVE reach (tx_id, depth) AS (
             SELECT src_tx_id, 1 FROM tx_flow WHERE dst_tx_id = -900014
           UNION
             SELECT f.src_tx_id, r.depth + 1 FROM reach r
             JOIN tx_flow f ON f.dst_tx_id = r.tx_id WHERE r.depth < 3)
         SELECT jsonb_agg(jsonb_build_array(tx_id, d)) FROM
           (SELECT tx_id, MIN(depth) d FROM reach WHERE tx_id <> -900014 GROUP BY tx_id) x),
         '[[-900016, 1], [-900013, 1], [-900015, 2], [-900012, 2], [-900011, 3]]');

-- Fixed-length self-joins (exact number of hops)
INSERT INTO check_results
SELECT 'SJ2 two-hop self-join -900008',
       pg_temp.same_rows(
         (SELECT jsonb_agg(DISTINCT f2.dst_tx_id) FROM tx_flow f1
          JOIN tx_flow f2 ON f2.src_tx_id = f1.dst_tx_id WHERE f1.src_tx_id = -900008),
         '[-900010]');

INSERT INTO check_results
SELECT 'SJ3 three-hop self-join -900011 (node-simple paths)',
       pg_temp.same_rows(
         (SELECT jsonb_agg(DISTINCT f3.dst_tx_id) FROM tx_flow f1
          JOIN tx_flow f2 ON f2.src_tx_id = f1.dst_tx_id
          JOIN tx_flow f3 ON f3.src_tx_id = f2.dst_tx_id
          WHERE f1.src_tx_id = -900011
            AND f1.dst_tx_id <> -900011
            AND f2.dst_tx_id NOT IN (-900011, f1.dst_tx_id)
            AND f3.dst_tx_id NOT IN (-900011, f1.dst_tx_id, f2.dst_tx_id)),
         '[-900014]');

-- Q07 / Q08 fan-in / fan-out (threshold 3, as in Mohamed's test)
INSERT INTO check_results
SELECT 'Q07 fan-in >= 3',
       pg_temp.same_rows(
         (SELECT jsonb_agg(jsonb_build_array(dst_tx_id, n)) FROM
           (SELECT dst_tx_id, count(*) n FROM tx_flow GROUP BY dst_tx_id HAVING count(*) >= 3) x),
         '[[-900004, 3]]');

INSERT INTO check_results
SELECT 'Q08 fan-out >= 3',
       pg_temp.same_rows(
         (SELECT jsonb_agg(jsonb_build_array(src_tx_id, n)) FROM
           (SELECT src_tx_id, count(*) n FROM tx_flow GROUP BY src_tx_id HAVING count(*) >= 3) x),
         '[[-900004, 3]]');

INSERT INTO check_results
SELECT 'Q08 fan-out >= 2',
       pg_temp.same_rows(
         (SELECT jsonb_agg(jsonb_build_array(src_tx_id, n)) FROM
           (SELECT src_tx_id, count(*) n FROM tx_flow GROUP BY src_tx_id HAVING count(*) >= 2) x),
         '[[-900004, 3], [-900013, 2]]');

-- Constraints reject invalid data (each attempt must fail)
DO $$
DECLARE stmt TEXT; ok INT := 0;
BEGIN
  FOREACH stmt IN ARRAY ARRAY[
    'INSERT INTO tx_flow VALUES (-900001, -900004)',   -- duplicate edge
    'INSERT INTO tx_flow VALUES (-900001, -900001)',   -- self-loop
    'INSERT INTO tx_flow VALUES (-900001, -999999)',   -- missing endpoint
    $q$INSERT INTO transactions VALUES (-999998, 'bad', 1, array_fill(0.0::float8, ARRAY[165]))$q$,
    $q$INSERT INTO transactions VALUES (-999997, 'licit', 1, ARRAY[1.0]::float8[])$q$
  ] LOOP
    BEGIN EXECUTE stmt; EXCEPTION WHEN integrity_constraint_violation THEN ok := ok + 1; END;
  END LOOP;
  INSERT INTO check_results VALUES ('CON constraints reject 5 invalid rows',
         CASE WHEN ok = 5 THEN 'PASS' ELSE 'FAIL — rejected ' || ok || '/5' END);
END $$;

SELECT test, result FROM check_results ORDER BY test;

-- Fail the SQL execution if any validation check fails.
DO $$
DECLARE
    failed_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO failed_count
    FROM check_results
    WHERE result <> 'PASS';

    IF failed_count > 0 THEN
        RAISE EXCEPTION
            'Synthetic validation failed: % failing checks',
            failed_count;
    END IF;

    RAISE NOTICE
        'PASS: All % synthetic validation checks passed.',
        (SELECT COUNT(*) FROM check_results);
END $$;

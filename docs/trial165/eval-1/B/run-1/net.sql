WITH variants AS (
    SELECT DISTINCT id, acct, amt FROM feed
), valid AS (
    SELECT id FROM variants GROUP BY id HAVING COUNT(*) = 1
), entries AS (
    SELECT acct, amt FROM variants JOIN valid USING (id)
)
SELECT a.name, COALESCE(SUM(e.amt), 0) AS net
FROM (SELECT DISTINCT name FROM accounts) AS a
LEFT JOIN entries AS e ON e.acct = a.name
GROUP BY a.name ORDER BY a.name;

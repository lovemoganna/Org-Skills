WITH variants AS (
    SELECT DISTINCT id, acct, amt FROM feed
), valid AS (
    SELECT id, MIN(acct) AS acct, MIN(amt) AS amt
    FROM variants
    GROUP BY id
    HAVING COUNT(*) = 1
)
SELECT a.name, COALESCE(SUM(v.amt), 0) AS net
FROM (SELECT DISTINCT name FROM accounts) AS a
LEFT JOIN valid AS v ON v.acct = a.name
GROUP BY a.name
ORDER BY a.name;

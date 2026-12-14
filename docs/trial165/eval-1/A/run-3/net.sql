WITH variants AS (
    SELECT DISTINCT id, acct, amt FROM feed
), valid AS (
    SELECT id FROM variants GROUP BY id HAVING COUNT(*) = 1
), postings AS (
    SELECT acct, amt FROM variants JOIN valid USING (id)
)
SELECT a.name, COALESCE(SUM(p.amt), 0) AS net
FROM accounts AS a
LEFT JOIN postings AS p ON p.acct = a.name
GROUP BY a.name
ORDER BY a.name;

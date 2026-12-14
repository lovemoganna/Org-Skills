WITH variants AS (
  SELECT DISTINCT id, acct, amt FROM feed
), accepted AS (
  SELECT id, MIN(acct) AS acct, MIN(amt) AS amt
  FROM variants GROUP BY id HAVING COUNT(*) = 1
)
SELECT a.name, COALESCE(SUM(t.amt), 0) AS net
FROM accounts AS a LEFT JOIN accepted AS t ON t.acct = a.name
GROUP BY a.name ORDER BY a.name;

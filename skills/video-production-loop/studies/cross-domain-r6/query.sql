WITH Account(uid, currency, balance) AS (
  VALUES ('A01','CNY',499.99::DECIMAL(10,2)),
         ('A02','CNY',500.00::DECIMAL(10,2)),
         ('A03','CNY',1999.99::DECIMAL(10,2)),
         ('A04','CNY',2000.00::DECIMAL(10,2)),
         ('A05','CNY',NULL::DECIMAL(10,2))
)
SELECT uid, currency, balance,
       CASE WHEN balance IS NULL THEN 'UNKNOWN'
            WHEN balance < 500 THEN 'LOW'
            WHEN balance < 2000 THEN 'MID'
            ELSE 'HIGH'
       END AS balance_band
FROM Account ORDER BY uid;

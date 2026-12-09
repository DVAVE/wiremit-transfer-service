SELECT 'customers' AS item, COUNT(*) AS total FROM customers
UNION ALL
SELECT 'recipients', COUNT(*) FROM recipients
UNION ALL
SELECT 'transfers', COUNT(*) FROM transfers
UNION ALL
SELECT 'status ' || status, COUNT(*) FROM transfers GROUP BY status
ORDER BY item;
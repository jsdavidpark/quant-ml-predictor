-- Days that do not have all 288 five-minute candles
SELECT 
    CAST(date AS DATE) AS day,
    COUNT(*) AS candle_count,
    288 - COUNT(*) AS missing_count
FROM candles
GROUP BY day
HAVING COUNT(*) < 288
ORDER BY day;
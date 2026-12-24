-- one row per complete day, with its realized volatilty
CREATE OR REPLACE TABLE daily_volatility AS

-- create a table with attributes for previous date and close
WITH with_previous AS (
    SELECT
        date, 
        high,
        low,
        close,
        LAG(date) OVER (ORDER BY date) AS previous_date,
        LAG(close) OVER (ORDER BY date) AS previous_close
    FROM candles
),

-- calculate returns only if adjacent rows has interval of 5 mins
returns AS (
    SELECT 
        CAST(date AS DATE) AS day,
        LN(high / low) AS log_range,
        CASE 
            WHEN date - previous_date = INTERVAL 5 MINUTE
            THEN LN(close / previous_close)
        END AS log_return
    FROM with_previous
)

-- calculate variance and volatility only for complete days
SELECT 
    day,
    SUM(log_return * log_return) AS realized_variance,
    SQRT(SUM(log_return * log_return)) AS realized_volatility,
    SQRT(SUM(log_range * log_range)) / (4 * LN(2)) AS parkinson_volatility
FROM returns 
GROUP BY day
HAVING COUNT(*) = 288
    AND COUNT(log_return)= 288
ORDER BY day;

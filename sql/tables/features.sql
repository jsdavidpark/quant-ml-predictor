-- one row per day: what we want to predict and information up to previous time F_{t-1}
CREATE OR REPLACE TABLE features AS

With daily AS (
    SELECT 
        day,
        LN(realized_volatility) AS log_volatility
    FROM daily_volatility

    UNION ALL

    SELECT 
        MAX(day) + 1 AS day,
        NULL AS log_volatility
    FROM daily_volatility
),

with_history AS (
    SELECT
        day,
        log_volatility,
        LAG(day) OVER (ORDER BY day) AS previous_day,
        LAG(log_volatility) OVER (ORDER BY day) AS yesterday_vol,
        AVG(log_volatility) OVER (
            ORDER BY day
            RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND INTERVAL 1 DAY PRECEDING
        ) AS average_7_days,
        AVG(log_volatility) OVER (
            ORDER BY day
            RANGE BETWEEN INTERVAL 30 DAYS PRECEDING AND INTERVAL 1 DAY PRECEDING
        ) AS average_30_days
    FROM daily        
)

SELECT 
    day,
    log_volatility AS target,
    yesterday_vol,
    average_7_days,
    average_30_days,
FROM with_history
-- skips days where yesterday is missing
WHERE day - previous_day = 1
    -- skip the first 30 days, as we don't have the history
    AND day >= (SELECT MIN(day) + 30 FROM daily)
ORDER BY day;
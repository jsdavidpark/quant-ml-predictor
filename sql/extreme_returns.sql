-- Five minutes prices moves biggere than 5%

-- put the previous candle's time and price on each row
WITH with_previous AS (
    SELECT
        date,
        close,
        LAG(date) OVER (ORDER BY date) AS previous_date,
        LAG(close) OVER (ORDER BY date) AS previous_close
    FROM candles
),

-- calculate the log return, but only when there is no gap (observe docs for reasoning)
returns AS (
    SELECT 
        date,
        previous_close,
        close,
        LN(close / previous_close) AS log_return
    FROM with_previous
    WHERE date - previous_date = INTERVAL 5 MINUTE
)

-- keep the big moves, largest first
SELECT 
    date,
    previous_close,
    close,
    ROUND(log_return * 100, 2) AS return_percent
FROM returns
WHERE ABS(log_return) > 0.05 -- bigger than 5% fluctuation
ORDER BY ABS(log_return) DESC;


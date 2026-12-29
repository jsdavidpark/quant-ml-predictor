-- One row per day, extra features for predicting that day's volatility.
CREATE OR REPLACE TABLE additional_volatility_features AS

WITH with_previous AS (
    SELECT
        date,
        close,
        LAG(date) OVER (ORDER BY date) AS previous_date,
        LAG(close) OVER (ORDER BY date) AS previous_close
    FROM candles
),

returns AS (
    SELECT
        date,
        CAST(date AS DATE) AS day,
        LN(close / previous_close) AS log_return
    FROM with_previous
    WHERE date - previous_date = INTERVAL 5 MINUTE
),

-- summarize each day: its total return, volatility of last 6 hours (18:00 to 24:00 UTC)
daily_summary AS (
    SELECT 
        day,
        SUM(log_return) AS day_return,
        SQRT(SUM(log_return * log_return) FILTER (WHERE HOUR(date) >= 18)) AS late_volatility
    FROM returns
    GROUP BY day
    HAVING COUNT(*) = 288
),

yesterday AS (
    SELECT 
        day + 1 AS day,
        day_return,
        late_volatility,
    FROM daily_summary
)

SELECT 
    day,
    -- gains and losses are separate, such that model can distinguish and react differently
    GREATEST(day_return, 0) AS yesterday_gain,
    GREATEST(-day_return, 0) AS yesterday_loss,

    -- log scale, like other volatility features
    LN(late_volatility) AS yesterday_late_vol,

    -- 1 for yes, 0 for no. BTC is calmer at weekends
    CAST(ISODOW(day) = 6 AS INTEGER) AS is_saturday,
    CAST(ISODOW(day) = 7 AS INTEGER) AS is_sunday,
    CAST(ISODOW(day) = 1 AS INTEGER) AS is_monday
FROM yesterday
ORDER BY day;
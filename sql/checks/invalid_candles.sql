-- Count candles that cannot be real. Every column after "candles" should be 0
SELECT 
    COUNT(*) AS candles,
    COUNT(*) - COUNT(DISTINCT date) AS duplicate_times,

    -- A missing value or inifinity would break the later calculations
    COUNT(*) FILTER (
        WHERE NOT COALESCE(ISFINITE(open + high + low + close + volume + quote_volume + n_trades + taker_buy_base + taker_buy_quote), FALSE)
    ) AS missing_values,

    -- prices must be above 0, high must be highest and low must be lowest
    COUNT(*) FILTER (
        WHERE low <= 0
            OR high < GREATEST(open, close)
            OR low > LEAST(open, close)
    ) AS invalid_prices,

    -- Amounts cannot be negative, and buyers cannot buy more than was traded
    COUNT(*) FILTER (
        WHERE LEAST(volume, quote_volume, n_trades, taker_buy_base, taker_buy_quote) < 0 
            OR taker_buy_base > volume
            OR taker_buy_quote > quote_volume
    ) AS invalid_amounts
FROM candles;


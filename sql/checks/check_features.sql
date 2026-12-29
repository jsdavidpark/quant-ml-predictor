-- how closely does each feature move with the target
SELECT 
    COUNT(*) AS days,
    MIN(day) AS first_day,
    ROUND(CORR(target, yesterday_vol), 2) AS yesterday_vol_corr,
    ROUND(CORR(target, average_7_days), 2) AS average_7_days,
    ROUND(CORR(target, average_30_days), 2) AS average_30_days
FROM features;
-- Monthly on-time %, by carrier, for trend charts.
SELECT
    date_trunc('month', ship_date)::DATE AS month,
    carrier,
    COUNT(*)                             AS shipments,
    ROUND(AVG(on_time) * 100, 1)         AS otd_pct
FROM shipments_enriched
GROUP BY 1, 2
ORDER BY 1, 2;

-- Core KPIs by carrier.
-- cost_index compares each carrier's unit cost to the lane+mode average,
-- so carriers running long or expensive lanes aren't unfairly penalized.
-- 1.00 = market average, 0.90 = 10% cheaper than average.
SELECT
    carrier,
    COUNT(*)                                            AS shipments,
    ROUND(SUM(total_cost), 0)                           AS total_spend,
    ROUND(AVG(on_time) * 100, 1)                        AS otd_pct,
    ROUND(AVG(tender_accepted) * 100, 1)                AS tender_accept_pct,
    ROUND(AVG(CASE WHEN on_time = 0 THEN days_late END), 2) AS avg_days_late_when_late,
    ROUND(AVG(has_claim) * 100, 2)                      AS claim_rate_pct,
    ROUND(SUM(damage_claim), 0)                         AS claim_dollars,
    ROUND(AVG(unit_cost / lane_benchmark_unit_cost), 3) AS cost_index
FROM shipments_enriched
GROUP BY carrier
ORDER BY total_spend DESC;

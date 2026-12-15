-- Weighted carrier scorecard (0-100).
-- Weights: on-time 40%, cost 25%, tender acceptance 20%, claims 15%.
-- Each metric is min-max scaled across carriers so 100 = best carrier on that metric.
WITH k AS (
    SELECT
        carrier,
        COUNT(*)                                       AS shipments,
        AVG(on_time)                                   AS otd,
        AVG(tender_accepted)                           AS accept,
        AVG(has_claim)                                 AS claim_rate,
        AVG(unit_cost / lane_benchmark_unit_cost)      AS cost_index
    FROM shipments_enriched
    GROUP BY carrier
),
scaled AS (
    SELECT
        *,
        100 * (otd - MIN(otd) OVER ()) / (MAX(otd) OVER () - MIN(otd) OVER ())                 AS otd_score,
        100 * (accept - MIN(accept) OVER ()) / (MAX(accept) OVER () - MIN(accept) OVER ())     AS accept_score,
        100 * (MAX(claim_rate) OVER () - claim_rate) / (MAX(claim_rate) OVER () - MIN(claim_rate) OVER ()) AS claim_score,
        100 * (MAX(cost_index) OVER () - cost_index) / (MAX(cost_index) OVER () - MIN(cost_index) OVER ()) AS cost_score
    FROM k
)
SELECT
    carrier,
    shipments,
    ROUND(otd * 100, 1)          AS otd_pct,
    ROUND(accept * 100, 1)       AS tender_accept_pct,
    ROUND(claim_rate * 100, 2)   AS claim_rate_pct,
    ROUND(cost_index, 3)         AS cost_index,
    ROUND(0.40 * otd_score + 0.25 * cost_score + 0.20 * accept_score + 0.15 * claim_score, 1) AS composite_score,
    CASE
        WHEN 0.40 * otd_score + 0.25 * cost_score + 0.20 * accept_score + 0.15 * claim_score >= 70 THEN 'Strategic'
        WHEN 0.40 * otd_score + 0.25 * cost_score + 0.20 * accept_score + 0.15 * claim_score >= 45 THEN 'Core'
        ELSE 'Probation'
    END AS tier
FROM scaled
ORDER BY composite_score DESC;

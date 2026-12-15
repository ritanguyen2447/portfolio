-- What-if: move volume off underperforming carrier-lane combos
-- (from 03_lane_exceptions) to the best-performing alternative carrier
-- on the same destination + mode: the cheapest carrier with OTD >= 92% (min 30 shipments).
-- Estimates late shipments avoided and the cost change.
WITH lane_carrier AS (
    SELECT destination, mode, carrier,
           COUNT(*)                                   AS shipments,
           AVG(on_time)                               AS otd,
           AVG(unit_cost / lane_benchmark_unit_cost)  AS cost_index,
           SUM(total_cost)                            AS spend
    FROM shipments_enriched
    GROUP BY destination, mode, carrier
),
lane_avg AS (
    SELECT destination, mode, AVG(on_time) AS lane_otd
    FROM shipments_enriched GROUP BY destination, mode
),
problems AS (
    SELECT lc.*
    FROM lane_carrier lc JOIN lane_avg la USING (destination, mode)
    WHERE lc.shipments >= 30 AND lc.otd - la.lane_otd <= -0.08
),
alternatives AS (
    SELECT p.destination, p.mode, p.carrier AS from_carrier,
           a.carrier AS to_carrier, a.otd AS to_otd, a.cost_index AS to_cost_index,
           ROW_NUMBER() OVER (PARTITION BY p.destination, p.mode, p.carrier
                              ORDER BY a.cost_index, a.otd DESC, a.carrier) AS rn
    FROM problems p
    JOIN lane_carrier a
      ON a.destination = p.destination AND a.mode = p.mode
     AND a.carrier <> p.carrier AND a.shipments >= 30 AND a.otd >= 0.92
)
SELECT
    p.destination, p.mode,
    p.carrier                                       AS from_carrier,
    alt.to_carrier,
    p.shipments                                     AS shipments_moved,
    ROUND(p.otd * 100, 1)                           AS from_otd_pct,
    ROUND(alt.to_otd * 100, 1)                      AS to_otd_pct,
    ROUND(p.shipments * (alt.to_otd - p.otd), 0)    AS late_shipments_avoided,
    ROUND(p.spend, 0)                               AS current_spend,
    ROUND(p.spend * alt.to_cost_index / p.cost_index, 0)            AS projected_spend,
    ROUND(p.spend * (alt.to_cost_index / p.cost_index - 1), 0)      AS cost_change
FROM problems p
JOIN alternatives alt
  ON alt.destination = p.destination AND alt.mode = p.mode
 AND alt.from_carrier = p.carrier AND alt.rn = 1
ORDER BY late_shipments_avoided DESC, p.destination, p.mode, p.carrier;

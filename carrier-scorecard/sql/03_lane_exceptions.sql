-- Carrier-lane combinations with on-time delivery well below that lane's average.
-- Minimum 30 shipments so we're not reacting to noise.
WITH lane_carrier AS (
    SELECT destination, mode, carrier,
           COUNT(*)      AS shipments,
           AVG(on_time)  AS otd
    FROM shipments_enriched
    GROUP BY destination, mode, carrier
),
lane_avg AS (
    SELECT destination, mode, AVG(on_time) AS lane_otd
    FROM shipments_enriched
    GROUP BY destination, mode
)
SELECT
    lc.destination, lc.mode, lc.carrier, lc.shipments,
    ROUND(lc.otd * 100, 1)                  AS carrier_otd_pct,
    ROUND(la.lane_otd * 100, 1)             AS lane_otd_pct,
    ROUND((lc.otd - la.lane_otd) * 100, 1)  AS gap_pts
FROM lane_carrier lc
JOIN lane_avg la USING (destination, mode)
WHERE lc.shipments >= 30
  AND lc.otd - la.lane_otd <= -0.08
ORDER BY gap_pts, lc.destination, lc.mode, lc.carrier;

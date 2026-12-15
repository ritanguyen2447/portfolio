-- Base view: one row per shipment with derived service and cost fields.
-- Every other query reads from this view.
CREATE OR REPLACE VIEW shipments_enriched AS
WITH s AS (
    SELECT
        *,
        origin || ' -> ' || destination                     AS lane,
        linehaul_cost + fuel_surcharge + accessorial_cost   AS total_cost,
        date_diff('day', promised_delivery, actual_delivery) AS days_late_raw
    FROM shipments
)
SELECT
    *,
    CASE WHEN days_late_raw <= 0 THEN 1 ELSE 0 END AS on_time,
    GREATEST(days_late_raw, 0)                     AS days_late,
    CASE WHEN damage_claim > 0 THEN 1 ELSE 0 END   AS has_claim,
    -- unit cost: $/mile for truckload, $/cwt (100 lbs) for LTL
    CASE WHEN mode = 'FTL' THEN total_cost / miles
         ELSE total_cost / (weight_lbs / 100.0) END AS unit_cost,
    -- benchmark: average unit cost for the same lane and mode across all carriers
    AVG(CASE WHEN mode = 'FTL' THEN total_cost / miles
             ELSE total_cost / (weight_lbs / 100.0) END)
        OVER (PARTITION BY origin, destination, mode) AS lane_benchmark_unit_cost
FROM s;

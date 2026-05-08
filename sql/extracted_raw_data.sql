WITH ranked_runs AS (
    SELECT
        pr.run_id,
        pr.product_id,
        pr.plant_id,
        pr.run_date,
        pr.shift,
        pr.actual_units    AS units_produced,
        pr.defective_units AS units_defective,
        pr.efficiency_pct,
        RANK() OVER (
            PARTITION BY pr.plant_id
            ORDER BY pr.efficiency_pct DESC
        ) AS efficiency_rank_in_plant
    FROM manufacturing.production_runs pr
)
SELECT
    rr.run_id,
    rr.run_date,
    rr.shift,
    rr.units_produced,
    rr.units_defective,
    rr.efficiency_pct,
    rr.efficiency_rank_in_plant,
    pl.plant_name,
    pl.city,
    pl.country,
    p.product_name,
    p.category,
    qc.check_date,
    qc.inspector,
    qc.sample_size,
    qc.passed,
    qc.failed,
    qc.defect_type,
    qc.severity,
    qc.action_taken,
    ROUND(
        rr.units_defective::numeric / NULLIF(rr.units_produced, 0) * 100, 2
    ) AS defect_rate_pct
FROM ranked_runs rr
JOIN manufacturing.plants              pl ON rr.plant_id   = pl.plant_id
JOIN manufacturing.products             p ON rr.product_id = p.product_id
LEFT JOIN manufacturing.quality_checks qc ON rr.run_id     = qc.run_id
ORDER BY rr.plant_id, rr.run_date, rr.shift
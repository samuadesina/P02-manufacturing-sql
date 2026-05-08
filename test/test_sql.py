
import os 
import psycopg2
from sqlalchemy import create_engine 
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.getenv("DB_URL"))
cur = conn.cursor()


TESTS = [
    (
        "All 5 tables accessible",
        """
        SELECT
            (SELECT COUNT(*) FROM manufacturing.production_runs),
            (SELECT COUNT(*) FROM manufacturing.quality_checks),
            (SELECT COUNT(*) FROM manufacturing.equipment),
            (SELECT COUNT(*) FROM manufacturing.plants),
            (SELECT COUNT(*) FROM manufacturing.products)
        """
    ),
    (
        "Join: production_runs x quality_checks",
        """
        SELECT COUNT(*)
        FROM manufacturing.production_runs pr
        LEFT JOIN manufacturing.quality_checks qc ON pr.run_id = qc.run_id
        """
    ),
    (
        "Aggregation: defect rate by plant and shift",
        """
        SELECT
            pl.plant_name,
            pr.shift,
            ROUND(SUM(pr.defective_units)::numeric / NULLIF(SUM(pr.actual_units), 0) * 100, 2) AS defect_rate_pct,
            ROUND(AVG(pr.efficiency_pct), 2) AS avg_efficiency
        FROM manufacturing.production_runs pr
        JOIN manufacturing.plants pl ON pr.plant_id = pl.plant_id
        GROUP BY pl.plant_name, pr.shift
        ORDER BY pl.plant_name, pr.shift
        """
    ),
    (
        "CTE + window function: efficiency rank within plant",
        """
        WITH ranked_runs AS (
            SELECT
                pr.run_id,
                pr.plant_id,
                pr.efficiency_pct,
                RANK() OVER (
                    PARTITION BY pr.plant_id
                    ORDER BY pr.efficiency_pct DESC
                ) AS efficiency_rank_in_plant
            FROM manufacturing.production_runs pr
        )
        SELECT COUNT(*) FROM ranked_runs WHERE efficiency_rank_in_plant = 1
        """
    ),
    (
        "Full join query returns rows",
        """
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
        SELECT COUNT(*)
        FROM ranked_runs rr
        JOIN manufacturing.plants              pl ON rr.plant_id   = pl.plant_id
        JOIN manufacturing.products             p ON rr.product_id = p.product_id
        LEFT JOIN manufacturing.quality_checks qc ON rr.run_id     = qc.run_id
        """
    ),
]

def run_tests():
    passed = 0
    failed = 0

    print("\n========== SQL TEST RESULTSS ==========\n")

    for name, sql in TESTS:
        try:
            cur.execute(sql)
            result = cur.fetchone()
            # Fail if any count is 0
            if result and all(v is not None and v != 0 for v in result):
                print(f"  ✅ PASS  {name}")
                print(f"          result: {result}")
                passed += 1
            else:
                print(f"  ❌ FAIL  {name}")
                print(f"          result: {result} (zero or null value)")
                failed += 1
        except Exception as e:
            print(f"  ❌ ERROR {name}")
            print(f"          {e}")
            conn.rollback()
            failed += 1

    print(f"\n======================================")
    print(f"  {passed} passed  |  {failed} failed")
    print(f"======================================\n")

    cur.close()
    conn.close()

if __name__ == "__main__":
    run_tests()
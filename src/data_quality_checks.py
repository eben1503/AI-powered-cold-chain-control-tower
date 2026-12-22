import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "coldchain.db"
REPORT_PATH = ROOT / "docs" / "data_quality_report.md"

# Each check returns the number of BAD rows. Zero means PASS.
CHECKS = [
    ("Shipments point to a valid product, carrier and lane",
     """SELECT COUNT(*) FROM fact_shipment s
        LEFT JOIN dim_product p ON p.product_id = s.product_id
        LEFT JOIN dim_carrier c ON c.carrier_id = s.carrier_id
        LEFT JOIN dim_lane l ON l.lane_id = s.lane_id
        WHERE p.product_id IS NULL OR c.carrier_id IS NULL OR l.lane_id IS NULL"""),
    ("Every child table points to an existing shipment",
     """SELECT COUNT(*) FROM (
          SELECT shipment_id FROM fact_temp_reading UNION ALL
          SELECT shipment_id FROM fact_milestone UNION ALL
          SELECT shipment_id FROM fact_excursion UNION ALL
          SELECT shipment_id FROM fact_claim) x
        WHERE shipment_id NOT IN (SELECT shipment_id FROM fact_shipment)"""),
    ("Pallets, quantity and value are positive",
     """SELECT COUNT(*) FROM fact_shipment
        WHERE pallets <= 0 OR quantity <= 0 OR shipment_value_usd <= 0"""),
    ("Delivery date exists only for delivered shipments",
     """SELECT COUNT(*) FROM fact_shipment
        WHERE (status = 'delivered' AND actual_delivery IS NULL)
           OR (status <> 'delivered' AND actual_delivery IS NOT NULL)"""),
    ("Delivery is never before ship date",
     "SELECT COUNT(*) FROM fact_shipment WHERE actual_delivery < ship_date"),
    ("No duplicate temperature readings",
     """SELECT COUNT(*) FROM (
          SELECT shipment_id, reading_time FROM fact_temp_reading
          GROUP BY shipment_id, reading_time HAVING COUNT(*) > 1)"""),
    ("Temperature and humidity are physically plausible",
     """SELECT COUNT(*) FROM fact_temp_reading
        WHERE temp_c < -100 OR temp_c > 60 OR humidity_pct < 0 OR humidity_pct > 100"""),
    ("Excursions have a valid time window and duration",
     """SELECT COUNT(*) FROM fact_excursion
        WHERE end_time < start_time OR duration_minutes <= 0"""),
    ("Excursion severity uses allowed values",
     "SELECT COUNT(*) FROM fact_excursion WHERE severity NOT IN ('minor','major','critical')"),
    ("Recovered amount never exceeds claimed amount",
     "SELECT COUNT(*) FROM fact_claim WHERE recovered_usd > claimed_usd"),
    ("Settled or rejected claims have a closed date",
     """SELECT COUNT(*) FROM fact_claim
        WHERE status IN ('settled','rejected') AND closed_date IS NULL"""),
    ("Claims exist only for shipments with a major or critical excursion",
     """SELECT COUNT(*) FROM fact_claim c WHERE NOT EXISTS (
          SELECT 1 FROM fact_excursion e
          WHERE e.shipment_id = c.shipment_id AND e.severity IN ('major','critical'))"""),
    ("Reconciliation: out-of-range readings always have an excursion record",
     """SELECT COUNT(DISTINCT t.shipment_id) FROM fact_temp_reading t
        JOIN fact_shipment s ON s.shipment_id = t.shipment_id
        JOIN dim_product p ON p.product_id = s.product_id
        WHERE (t.temp_c < p.min_temp_c OR t.temp_c > p.max_temp_c)
          AND t.shipment_id NOT IN (SELECT shipment_id FROM fact_excursion)"""),
]

conn = sqlite3.connect(DB_PATH)
results = []
for name, sql in CHECKS:
    bad = conn.execute(sql).fetchone()[0]
    results.append((name, bad))
    print("PASS" if bad == 0 else "FAIL", "-", name, f"({bad} bad rows)")

# Write a report you can show on GitHub
lines = ["# Data Quality Report", "",
         f"Run: {datetime.now():%Y-%m-%d %H:%M}", "",
         "| Check | Result | Bad rows |", "|---|---|---|"]
for name, bad in results:
    lines.append(f"| {name} | {'PASS' if bad == 0 else 'FAIL'} | {bad} |")
REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

failed = sum(1 for _, bad in results if bad)
print(f"\n{len(results) - failed}/{len(results)} checks passed. Report: {REPORT_PATH}")
conn.close()
sys.exit(1 if failed else 0)
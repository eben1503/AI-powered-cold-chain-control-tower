import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "coldchain.db"

# (id, name, category, min_temp, max_temp, max_excursion_min, unit_value_usd)
products = [
    (1, "BioVax Alpha", "2-8C", 2, 8, 30, 120.0),
    (2, "OncoBio Beta", "2-8C", 2, 8, 60, 950.0),
    (3, "CardioTab Gamma", "15-25C", 15, 25, 120, 8.0),
    (4, "NeuroTab Delta", "15-25C", 15, 25, 180, 15.0),
    (5, "mRNA-Shield Epsilon", "-70C", -80, -60, 15, 300.0),
    (6, "mRNA-Shield Zeta", "-70C", -80, -60, 20, 450.0),
]

# (id, name, mode)  - fictional carriers
carriers = [
    (1, "SkyFreight Express", "air"),
    (2, "GlobalCool Air Cargo", "air"),
    (3, "OceanBridge Lines", "ocean"),
    (4, "BlueWave Reefer", "ocean"),
    (5, "RoadRunner Cold Logistics", "road"),
]

# (id, city, country, region, type)
locations = [
    (1, "Mumbai", "India", "Asia", "airport"),
    (2, "Chennai", "India", "Asia", "airport"),
    (3, "Frankfurt", "Germany", "Europe", "hub"),
    (4, "Brussels", "Belgium", "Europe", "hub"),
    (5, "Amsterdam", "Netherlands", "Europe", "airport"),
    (6, "Dubai", "UAE", "Middle East", "hub"),
    (7, "Singapore", "Singapore", "Asia", "hub"),
    (8, "Shanghai", "China", "Asia", "port"),
    (9, "Memphis", "USA", "North America", "hub"),
    (10, "Chicago", "USA", "North America", "airport"),
    (11, "Sao Paulo", "Brazil", "South America", "airport"),
    (12, "Johannesburg", "South Africa", "Africa", "airport"),
    (13, "Nairobi", "Kenya", "Africa", "airport"),
    (14, "Sydney", "Australia", "Oceania", "airport"),
    (15, "London", "UK", "Europe", "airport"),
]

# (id, origin_location_id, destination_location_id, mode)
lanes = [
    (1, 4, 2, "air"), (2, 4, 9, "air"), (3, 3, 6, "air"),
    (4, 9, 11, "air"), (5, 3, 12, "air"), (6, 5, 13, "air"),
    (7, 7, 14, "air"), (8, 8, 3, "ocean"), (9, 2, 6, "air"),
    (10, 10, 15, "air"), (11, 1, 5, "ocean"), (12, 3, 4, "road"),
    (13, 9, 10, "road"), (14, 15, 5, "road"),
]

# one row per day of 2026
dates = []
d = date(2026, 1, 1)
while d <= date(2026, 12, 31):
    dates.append((int(d.strftime("%Y%m%d")), d.isoformat(), d.year,
                  d.month, d.isocalendar()[1], d.strftime("%A")))
    d += timedelta(days=1)

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

conn.executemany("INSERT OR REPLACE INTO dim_product VALUES (?,?,?,?,?,?,?)", products)
conn.executemany("INSERT OR REPLACE INTO dim_carrier VALUES (?,?,?)", carriers)
conn.executemany("INSERT OR REPLACE INTO dim_location VALUES (?,?,?,?,?)", locations)
conn.executemany("INSERT OR REPLACE INTO dim_lane VALUES (?,?,?,?)", lanes)
conn.executemany("INSERT OR REPLACE INTO dim_date VALUES (?,?,?,?,?,?)", dates)
conn.commit()

for t in ["dim_product", "dim_carrier", "dim_location", "dim_lane", "dim_date"]:
    n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {n} rows")
conn.close()
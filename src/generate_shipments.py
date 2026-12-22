import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)  # same data every run

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "coldchain.db"
NOW = datetime(2026, 12, 22, 12, 0)  # "today" inside the dataset
N_SHIPMENTS = 1500
FMT = "%Y-%m-%d %H:%M:%S"

CARRIER_RISK = {1: 1.0, 2: 0.7, 3: 1.2, 4: 1.6, 5: 1.0}  # higher = worse
HOLD_REASONS = ["customs clearance", "documentation error", "carrier capacity",
                "weather", "security inspection", "strike"]
TRANSIT_HOURS = {"air": (48, 120), "road": (24, 48), "ocean": (240, 480)}
MILESTONES = [("pickup", 0.0), ("departed", 0.1), ("customs", 0.5),
              ("arrived", 0.9), ("delivered", 1.0)]


def fmt(dt):
    return dt.strftime(FMT)


conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()

# Clear old fact data (children first) so the script can be rerun
for t in ["fact_temp_reading", "fact_milestone", "fact_excursion",
          "fact_claim", "fact_shipment", "fact_risk_event"]:
    cur.execute(f"DELETE FROM {t}")

# Load dimensions
products = cur.execute(
    "SELECT product_id, temp_category, min_temp_c, max_temp_c, unit_value_usd "
    "FROM dim_product").fetchall()
carriers_by_mode = {}
for cid, mode in cur.execute("SELECT carrier_id, mode FROM dim_carrier"):
    carriers_by_mode.setdefault(mode, []).append(cid)
lanes = cur.execute("""
    SELECT l.lane_id, l.origin_location_id, l.destination_location_id,
           l.mode, o.region, d.region
    FROM dim_lane l
    JOIN dim_location o ON o.location_id = l.origin_location_id
    JOIN dim_location d ON d.location_id = l.destination_location_id
""").fetchall()
hubs = [r[0] for r in cur.execute(
    "SELECT location_id FROM dim_location WHERE location_type='hub'")]

# Risk events (geopolitical, weather, strike, customs)
regions = ["Europe", "Asia", "Middle East", "North America",
           "South America", "Africa", "Oceania"]
risk_rows = []
for i in range(1, 41):
    start = datetime(2026, 1, 1) + timedelta(days=random.randint(0, 350))
    end = start + timedelta(days=random.randint(2, 21))
    risk_rows.append((i, random.choice(["geopolitical", "weather", "strike", "customs"]),
                      random.choice(regions), random.choice(["low", "medium", "high"]),
                      start.date().isoformat(), end.date().isoformat()))
cur.executemany("INSERT INTO fact_risk_event VALUES (?,?,?,?,?,?)", risk_rows)
events = [(r[2], datetime.fromisoformat(r[4]), datetime.fromisoformat(r[5]) + timedelta(days=1))
          for r in risk_rows]

shipments, milestones, readings = [], [], []
milestone_id = reading_id = 0

for sid in range(1, N_SHIPMENTS + 1):
    lane_id, origin, dest, mode, o_region, d_region = random.choice(lanes)
    carrier_id = random.choice(carriers_by_mode[mode])
    # no ultra-cold products by ocean
    pool = [p for p in products if not (mode == "ocean" and p[1] == "-70C")]
    pid, cat, tmin, tmax, unit_value = random.choice(pool)

    ship_date = datetime(2026, 1, 1) + timedelta(hours=random.randint(0, 24 * 353))
    lo, hi = TRANSIT_HOURS[mode]
    planned_hours = random.randint(lo, hi)
    planned_delivery = ship_date + timedelta(hours=planned_hours)

    # Active risk event on this route during the trip? Worse delays and excursions.
    at_risk = any(r in (o_region, d_region) and s <= planned_delivery and e >= ship_date
                  for r, s, e in events)
    risk_mult = 2.0 if at_risk else 1.0

    # Delay in hours: mostly small, sometimes long
    scale = CARRIER_RISK[carrier_id] * risk_mult * (2 if mode == "ocean" else 1)
    delay = min(random.expovariate(1 / (10 * scale)), 240)
    hold_threshold = 72 if mode == "ocean" else 24
    hold_reason = random.choice(HOLD_REASONS) if delay > hold_threshold else None

    actual_hours = planned_hours + delay
    actual_delivery = ship_date + timedelta(hours=actual_hours)
    delivered = actual_delivery <= NOW
    status = "delivered" if delivered else ("on_hold" if hold_reason else "in_transit")

    pallets = random.randint(1, 20)
    quantity = pallets * random.randint(50, 300)
    shipments.append((sid, pid, carrier_id, lane_id, pallets, quantity,
                      round(quantity * unit_value, 2), fmt(ship_date),
                      fmt(planned_delivery),
                      fmt(actual_delivery) if delivered else None,
                      status, hold_reason))

    # Milestones (actual time stays empty if it has not happened yet)
    transit_hub = random.choice(hubs)
    loc_for = {"pickup": origin, "departed": origin, "customs": transit_hub,
               "arrived": dest, "delivered": dest}
    for name, frac in MILESTONES:
        planned = ship_date + timedelta(hours=planned_hours * frac)
        actual = planned + timedelta(hours=delay * frac)
        milestone_id += 1
        milestones.append((milestone_id, sid, name, fmt(planned),
                           fmt(actual) if actual <= NOW else None, loc_for[name]))

    # Temperature readings every 30 minutes, up to delivery or "now"
    end_time = min(NOW, actual_delivery)
    n = int((end_time - ship_date).total_seconds() // 1800)
    mid, half = (tmin + tmax) / 2, (tmax - tmin) / 2

    exc_start = exc_len = direction = delta = None
    p_exc = min(0.9, 0.10 * CARRIER_RISK[carrier_id] * risk_mult)
    if random.random() < p_exc and n > 20:
        exc_len = min(16, 1 + int(random.expovariate(1 / 2.5)))   # mostly short, sometimes long
        exc_start = random.randint(2, n - exc_len - 1)
        direction = random.choice([-1, 1])            # too cold or too warm
        delta = random.uniform(0.5, 8) * (half / 3)   # how far outside the range

    for k in range(n):
        temp = mid + random.gauss(0, half * 0.2)
        temp = max(tmin + 0.1 * half, min(tmax - 0.1 * half, temp))  # stay in range
        if exc_start is not None and exc_start <= k < exc_start + exc_len:
           temp = max(-90, (tmax if direction == 1 else tmin) + direction * delta)
        progress = (k * 0.5) / actual_hours
        loc = origin if progress < 0.15 else (dest if progress > 0.85 else transit_hub)
        reading_id += 1
        readings.append((reading_id, sid, fmt(ship_date + timedelta(minutes=30 * k)),
                         round(temp, 2), round(random.uniform(30, 60), 1), loc))

cur.executemany("INSERT INTO fact_shipment VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", shipments)
cur.executemany("INSERT INTO fact_milestone VALUES (?,?,?,?,?,?)", milestones)
cur.executemany("INSERT INTO fact_temp_reading VALUES (?,?,?,?,?,?)", readings)
conn.commit()

for t in ["fact_shipment", "fact_milestone", "fact_temp_reading", "fact_risk_event"]:
    count = cur.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
    print(t + ":", count, "rows")
print(cur.execute("SELECT status, COUNT(*) FROM fact_shipment GROUP BY status").fetchall())
conn.close()
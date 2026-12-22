import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

random.seed(7)

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "coldchain.db"
NOW = datetime(2026, 12, 22, 12, 0)
FMT = "%Y-%m-%d %H:%M:%S"
READING_GAP = timedelta(minutes=30)

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cur = conn.cursor()
cur.execute("DELETE FROM fact_claim")
cur.execute("DELETE FROM fact_excursion")

# 1. Find every reading outside the product's stability range
rows = cur.execute("""
    SELECT t.shipment_id, t.reading_time, t.temp_c,
           p.max_excursion_minutes, s.shipment_value_usd
    FROM fact_temp_reading t
    JOIN fact_shipment s ON s.shipment_id = t.shipment_id
    JOIN dim_product p ON p.product_id = s.product_id
    WHERE t.temp_c < p.min_temp_c OR t.temp_c > p.max_temp_c
    ORDER BY t.shipment_id, t.reading_time
""").fetchall()

# 2. Group consecutive bad readings into one excursion
episodes, ep = [], None
for sid, ts, temp, allowed, value in rows:
    t = datetime.strptime(ts, FMT)
    if ep and ep["sid"] == sid and t - ep["last"] == READING_GAP:
        ep["last"] = t
        ep["min"] = min(ep["min"], temp)
        ep["max"] = max(ep["max"], temp)
    else:
        if ep:
            episodes.append(ep)
        ep = dict(sid=sid, start=t, last=t, min=temp, max=temp,
                  allowed=allowed, value=value)
if ep:
    episodes.append(ep)

# 3. Classify severity, set CAPA status, create claims
exc_rows, claim_rows = [], []
claim_id = 0
for i, e in enumerate(episodes, start=1):
    duration = int((e["last"] - e["start"]).total_seconds() // 60) + 30
    ratio = duration / e["allowed"]
    severity = "minor" if ratio <= 1 else ("major" if ratio <= 4 else "critical")

    age_days = (NOW - e["last"]).days
    if severity == "minor":
        capa = "closed"
    elif age_days > 60:
        capa = random.choices(["closed", "in_progress"], [0.85, 0.15])[0]
    elif age_days > 14:
        capa = random.choices(["closed", "in_progress", "open"], [0.4, 0.4, 0.2])[0]
    else:
        capa = random.choices(["open", "in_progress"], [0.7, 0.3])[0]

    exc_rows.append((i, e["sid"], e["start"].strftime(FMT), e["last"].strftime(FMT),
                     duration, round(e["min"], 2), round(e["max"], 2), severity, capa))

    # Claims only for major or critical excursions, about 80% of the time
    if severity != "minor" and random.random() < 0.8:
        share = random.uniform(0.2, 0.5) if severity == "major" else random.uniform(0.7, 1.0)
        claimed = round(e["value"] * share, 2)
        filed = e["last"] + timedelta(days=random.randint(1, 5))
        if filed > NOW:
            continue  # not filed yet
        roll = random.random()
        status = "settled" if roll < 0.55 else ("rejected" if roll < 0.70 else "negotiating")
        closed, recovered = None, 0.0
        if status in ("settled", "rejected"):
            closed = filed + timedelta(days=random.randint(20, 90))
            if closed > NOW:
                status, closed = random.choice(["filed", "negotiating"]), None
            elif status == "settled":
                recovered = round(claimed * random.uniform(0.4, 0.9), 2)
        claim_id += 1
        claim_rows.append((claim_id, e["sid"], claimed, recovered, status,
                           filed.strftime("%Y-%m-%d"),
                           closed.strftime("%Y-%m-%d") if closed else None))

cur.executemany("INSERT INTO fact_excursion VALUES (?,?,?,?,?,?,?,?,?)", exc_rows)
cur.executemany("INSERT INTO fact_claim VALUES (?,?,?,?,?,?,?)", claim_rows)
conn.commit()

# Summary
print("excursions:", len(exc_rows), "| claims:", len(claim_rows))
print("by severity:", cur.execute(
    "SELECT severity, COUNT(*) FROM fact_excursion GROUP BY severity").fetchall())
print("claims by status:", cur.execute(
    "SELECT status, COUNT(*) FROM fact_claim GROUP BY status").fetchall())
print("shipments with excursion:", cur.execute(
    "SELECT COUNT(DISTINCT shipment_id) FROM fact_excursion").fetchone()[0], "of 1500")
conn.close()
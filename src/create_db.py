import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "coldchain.db"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"

# Start fresh each run so the script is safe to repeat
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
conn.executescript(SCHEMA_PATH.read_text())

tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
).fetchall()
print(f"Created {len(tables)} tables:")
for (name,) in tables:
    print(" -", name)

conn.close()

import os
import sys
import sqlite3
import requests

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "resolution=merge-duplicates"
}

DB_PATH = sys.argv[1]
TABLE_NAME = os.environ.get("SUPABASE_TABLE", "python_traffic_records")

if not os.path.isfile(DB_PATH):
    raise FileNotFoundError(DB_PATH)

con = sqlite3.connect(DB_PATH)
con.row_factory = sqlite3.Row

total = 0

for table in ["flow", "incidents", "weather"]:

    rows = con.execute(
        f"SELECT * FROM {table}"
    ).fetchall()

    records = []

    for row in rows:
        data = dict(row)

        location_id = (
            data["point_id"]
            if table == "flow"
            else data["area"]
        )

        records.append({
            "record_type": table,
            "ts_utc": data["ts_utc"],
            "location_id": location_id,
            "area": data["area"],
            "payload": data
        })

    if not records:
        continue

    response = requests.post(
        f"{SUPABASE_URL}/rest/v1/python_traffic_records",
        headers=HEADERS,
        params={
            "on_conflict": "record_type,ts_utc,location_id"
        },
        json=records,
        timeout=30
    )

    response.raise_for_status()

    total += len(records)

    print(f"{table}: {len(records)} records uploaded")

con.close()

if total == 0:
    raise RuntimeError("No records available to upload")

print(f"Successfully uploaded {total} records")

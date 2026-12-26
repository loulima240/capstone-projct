"""
Copy the games data from data/padel_games.xlsx into MongoDB, once.

Run with:  uv run python upload_data.py

Needs MONGODB_URI in .env. Each table becomes one collection of the same name; a table
already there is replaced, so running it again is safe. The goals are not touched.
"""
import pandas as pd

from padelbuddy import config, data, store

if not config.MONGODB_URI:
    raise SystemExit("No MONGODB_URI in .env: nothing to upload to.")
if not config.GAMES_FILE.exists():
    raise SystemExit(f"No data at {config.GAMES_FILE}. Copy padel_games.xlsx into the data/ folder.")

db = store.database()
tables = pd.read_excel(config.GAMES_FILE, sheet_name=data.RAW_TABLES)
for name, frame in tables.items():
    rows = frame.to_dict("records")
    db.drop_collection(name)
    for start in range(0, len(rows), 10_000):  # in batches: one request per 10 000 rows
        db[name].insert_many(rows[start:start + 10_000])
    print(f"{name}: {db[name].count_documents({})} documents")

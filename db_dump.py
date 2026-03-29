import sqlite3
import os

db_path = 'instance/vault.db'
if not os.path.exists(db_path):
    print(f"Database {db_path} not found.")
    exit(1)

conn = sqlite3.connect(db_path)
c = conn.cursor()

# Get all tables
c.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = c.fetchall()

for table in tables:
    table_name = table[0]
    print(f"\n--- TABLE: {table_name} ---")
    
    # Get columns
    c.execute(f"PRAGMA table_info({table_name})")
    columns = [col[1] for col in c.fetchall()]
    print(f"Columns: {', '.join(columns)}")
    
    # Get data
    c.execute(f"SELECT * FROM {table_name} LIMIT 20")
    rows = c.fetchall()
    if not rows:
        print(" (No records found)")
    else:
        for row in rows:
            print(row)

conn.close()

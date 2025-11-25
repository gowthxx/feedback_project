import os
import psycopg2

DB_CONFIG = {
    'host': 'localhost',
    'database': 'feedbackdb',
    'user': 'postgres',
    'password': os.environ.get('DB_PASSWORD', 'newpassword123'),
    'port': 5432,
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute("SELECT id, name, email, response_sent, category, timestamp FROM feedback ORDER BY id DESC LIMIT 50")
rows = cur.fetchall()
print(f"Recent rows (up to 50): {len(rows)}")
for r in rows:
    print(r)

cur.execute("SELECT COUNT(*) FROM feedback WHERE response_sent = False")
unprocessed = cur.fetchone()[0]
print(f"\nUnprocessed feedback count: {unprocessed}")

cur.close()
conn.close()

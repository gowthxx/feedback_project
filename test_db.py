import psycopg2
import os

DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

try:
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM feedback LIMIT 5")
    rows = cursor.fetchall()
    print("DB Data:")
    for row in rows:
        print(row)
    cursor.close()
    conn.close()
    print("DB connection successful.")
except Exception as e:
    print("DB Error:", str(e))

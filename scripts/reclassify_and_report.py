import os
import sys
import psycopg2
# ensure scripts package path is importable
sys.path.insert(0, os.path.dirname(__file__))
from classifier_utils import classify_text

DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()
cur.execute("SELECT id, email, feedback, category FROM feedback ORDER BY id DESC LIMIT 200")
rows = cur.fetchall()
print('Checking latest rows (up to 200)')
for fid, email, text, old_cat in rows:
    try:
        new_cat = classify_text(text)
        if new_cat != old_cat:
            cur.execute("UPDATE feedback SET category=%s WHERE id=%s", (new_cat, fid))
            conn.commit()
            print(f'Updated id={fid} email={email}: {old_cat} -> {new_cat}  | text={text[:80]}')
        else:
            print(f'id={fid} email={email} unchanged: {old_cat}')
    except Exception as e:
        print('Error processing id', fid, e)

cur.close()
conn.close()
print('Done')

import os
import psycopg2
import pickle
import numpy as np
import os, sys
# ensure scripts path is importable when run from project root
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
cur.execute("SELECT id, email, feedback FROM feedback")
rows = cur.fetchall()
print('Found', len(rows), 'rows to (re)classify')
for fid, email, text in rows:
    try:
        category = classify_text(text)
        cur.execute("UPDATE feedback SET category=%s WHERE id=%s", (category, fid))
        conn.commit()
        print(f'Classified id={fid} -> {category}')
    except Exception as e:
        print('Error classifying id', fid, e)

cur.close()
conn.close()
print('Done')
        pred = np.argmax(model.predict(pad), axis=-1)[0]

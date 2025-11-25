import os
import pandas as pd
import psycopg2
import gspread
from oauth2client.service_account import ServiceAccountCredentials

DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

scope = ["https://spreadsheets.google.com/feeds","https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("creds/credentials.json", scope)
client = gspread.authorize(creds)
sheet = client.open("Feedback Form Responses").sheet1
data = pd.DataFrame(sheet.get_all_records())
print('Columns:', data.columns.tolist())

cols = [str(c) for c in data.columns]

def find_col(key_words):
    for c in cols:
        lc = c.lower()
        for w in key_words:
            if w in lc:
                return c
    return None

email_key = find_col(['email', 'e-mail'])
name_key = find_col(['name'])
timestamp_key = find_col(['timestamp', 'time'])
feedback_key = find_col(['feedback', 'comment', 'response', 'suggestion', 'thank', 'further'])
if feedback_key is None:
    for c in reversed(cols):
        if c not in (email_key, name_key, timestamp_key) and c.strip() != '':
            feedback_key = c
            break

print(f"Detected columns -> email: {email_key}, name: {name_key}, feedback: {feedback_key}, timestamp: {timestamp_key}")

for index, row in data.iterrows():
    try:
        email_val = row.get(email_key, '') if email_key else ''
        feedback_val = row.get(feedback_key, '') if feedback_key else ''
        name_val = row.get(name_key, 'Unknown') if name_key else 'Unknown'
        ts_val = row.get(timestamp_key, 'Unknown') if timestamp_key else 'Unknown'
        if not email_val or not feedback_val:
            print(f"Skipping row {index}: missing email or feedback")
            continue
        cursor.execute("SELECT id FROM feedback WHERE email=%s AND feedback=%s", (email_val, feedback_val))
        if cursor.fetchone() is None:
            cursor.execute("""
                INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (name_val, email_val, feedback_val, ts_val, None, False))
            conn.commit()
            print(f"Inserted row {index} -> {email_val}")
        else:
            print(f"Already exists: {email_val}")
    except Exception as e:
        print(f"Error processing row {index}: {e}")

cursor.close()
conn.close()
print('Done')

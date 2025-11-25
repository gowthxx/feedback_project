# feedback_project/process_sheet.py
import os
import pandas as pd
import numpy as np
import psycopg2
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences
import pickle
import re
import nltk
from nltk.corpus import stopwords
import smtplib
from email.mime.text import MIMEText
import logging

import sys
# allow importing local scripts when running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scripts'))
from classifier_utils import classify_text

nltk.download('stopwords')
stop_words = set(stopwords.words('english'))

# ---------------- Logging ----------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/process_sheet.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

# ---------------- Database ----------------
DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

# ---------------- Google Sheet ----------------
scope = ["https://spreadsheets.google.com/feeds","https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("creds/credentials.json", scope)
client = gspread.authorize(creds)

# ---------------- ML Model ----------------

# model/tokenizer loading is handled by classifier_utils when needed

# ---------------- Response Dataset ----------------
response_df = pd.read_csv("data/response_dataset.csv")

# ---------------- Email ----------------
SMTP_SENDER = "gowtham4835@gmail.com"
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', 'jebo vuea gwzd xnxn')

def send_email(to_email, feedback_category):
    response_row = response_df[response_df['category'] == feedback_category]
    message = response_row['auto_response'].values[0] if not response_row.empty else "Thank you for your feedback."
    msg = MIMEText(message)
    msg["Subject"] = "Acknowledgment: Feedback Received"
    msg["From"] = SMTP_SENDER
    msg["To"] = to_email
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SMTP_SENDER, SMTP_PASSWORD)
            server.send_message(msg)
        logging.info(f"Email sent to {to_email}")
        print(f"📧 Email sent to {to_email}")
        return True
    except Exception as e:
        logging.exception(f"Failed to send email to {to_email}: {e}")
        print(f"❌ Failed to send email to {to_email}: {e}")
        return False

def classify_feedback(text):
    # use shared classifier utility (includes keyword overrides)
    try:
        return classify_text(text)
    except Exception:
        # fallback: return 'Suggestion' if classification fails
        return 'Suggestion'

# ---------------- Processing ----------------
def process_all():
    sheet = client.open("Feedback Form Responses").sheet1
    data = pd.DataFrame(sheet.get_all_records())
    print("Sheet columns:", data.columns.tolist())
    print("Number of rows in sheet:", len(data))

    # --- Robust column detection ---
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

    # fallback: if feedback_key not found, pick the last non-empty column excluding email/name/timestamp
    if feedback_key is None:
        for c in reversed(cols):
            if c not in (email_key, name_key, timestamp_key) and c.strip() != '':
                feedback_key = c
                break

    print(f"Detected columns -> email: {email_key}, name: {name_key}, feedback: {feedback_key}, timestamp: {timestamp_key}")

    for index, row in data.iterrows():
        try:
            print(f"Processing row {index}: {row.to_dict()}")
            if email_key and feedback_key:
                email_val = row.get(email_key, '')
                feedback_val = row.get(feedback_key, '')
                print(f"Checking for duplicate: email={email_val}, feedback={feedback_val}")
                cursor.execute("SELECT * FROM feedback WHERE email=%s AND feedback=%s", (email_val, feedback_val))
                if cursor.fetchone() is None:
                    if name_key and timestamp_key:
                        cursor.execute("""
                            INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (row.get(name_key, 'Unknown'), email_val, feedback_val, row.get(timestamp_key, 'Unknown'), None, False))
                    else:
                        cursor.execute("""
                            INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, ('Unknown', email_val, feedback_val, 'Unknown', None, False))
                    conn.commit()
                    print(f"Inserted new feedback from {row.get(name_key, 'Unknown')} to {row[email_key]}")
                    logging.info(f"Inserted new feedback from {row.get(name_key, 'Unknown')} to {row[email_key]}")
                else:
                    print(f"Feedback already exists for {row[email_key]}")
                    logging.info(f"Feedback already exists for {row[email_key]}")
            else:
                print(f"Missing email or feedback key in row {index}")
                logging.warning(f"Missing email or feedback key in row {index}")
        except Exception as e:
            print(f"Failed to process row {index}: {e}")
            logging.exception(f"Failed to process row {index}: {e}")
    cursor.execute("SELECT id, email, feedback FROM feedback WHERE response_sent=False")
    new_feedbacks = cursor.fetchall()
    print(f"Found {len(new_feedbacks)} pending feedbacks to process")
    logging.info(f"Found {len(new_feedbacks)} pending feedbacks to process")
    for feedback_id, email, text in new_feedbacks:
        print(f"Processing pending feedback ID {feedback_id} for {email}: {text[:50]}...")
        category = classify_feedback(text)
        cursor.execute("UPDATE feedback SET category=%s WHERE id=%s", (category, feedback_id))
        conn.commit()
        print(f"Classified as: {category}")
        logging.info(f"Classified feedback ID {feedback_id} as {category}")
        sent_ok = send_email(email, category)
        if sent_ok:
            cursor.execute("UPDATE feedback SET response_sent=True WHERE id=%s", (feedback_id,))
            conn.commit()
            print(f"Marked response_sent=True for ID {feedback_id}")
            logging.info(f"Marked response_sent=True for ID {feedback_id}")
        else:
            logging.warning(f"Email failed for feedback ID {feedback_id}; left response_sent=False for retry")
    print("✅ Cycle completed.")
    logging.info("Cycle completed.")

if __name__ == "__main__":
    process_all()

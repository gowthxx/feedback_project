# full_feedback_pipeline.py

# -----------------------------
# Imports
# -----------------------------
import os
import logging
import pandas as pd
import numpy as np
import psycopg2
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
from tensorflow.keras.models import load_model
import pickle
import smtplib
from email.mime.text import MIMEText
import re
import nltk
from nltk.corpus import stopwords

# ---------------- Logging ----------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/process_sheet.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

nltk.download('stopwords', quiet=True)
stop_words = set(stopwords.words('english'))

# ---------------- Database ----------------
DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": "newpassword123",
    "port": 5432
}

conn = psycopg2.connect(**DB_CONFIG)
cursor = conn.cursor()

# ---------------- Google Sheets ----------------
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("creds/credentials.json", scope)
client = gspread.authorize(creds)

# ---------------- ML Model ----------------
logging.info("Loading model and tokenizer...")
model = load_model("models/rnn_feedback_model.h5")
with open("models/tokenizer.pkl", "rb") as f:
    tokenizer = pickle.load(f)
with open("models/label_encoder.pkl", "rb") as f:
    label_encoder = pickle.load(f)

# ---------------- Response Templates ----------------
response_df = pd.read_csv("data/response_dataset.csv")

# ---------------- Email ----------------
SMTP_SENDER = "gowtham4835@gmail.com"
SMTP_PASSWORD = "jebo vuea gwzd xnxn"  # Gmail app password

def send_email(to_email, feedback_category):
    response_row = response_df[response_df['category'] == feedback_category]
    message = response_row['auto_response'].values[0] if not response_row.empty else "Thank you for your feedback."
    subject = "Acknowledgment: Feedback Received"
    try:
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = SMTP_SENDER
        msg["To"] = to_email

        server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        server.login(SMTP_SENDER, SMTP_PASSWORD)
        server.sendmail(SMTP_SENDER, [to_email], msg.as_string())
        server.quit()
        logging.info(f"Email sent to {to_email}")
        print(f"📧 Email sent to {to_email}")
    except Exception as e:
        logging.exception(f"Failed to send email to {to_email}: {e}")
        print(f"❌ Failed to send email to {to_email}: {e}")

# ---------------- Processing ----------------
def classify_feedback(text):
    text = str(text).lower()
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    text = ' '.join([w for w in text.split() if w not in stop_words])
    seq = tokenizer.texts_to_sequences([text])
    pad_seq = pad_sequences(seq, maxlen=100, padding='post')
    pred = np.argmax(model.predict(pad_seq), axis=-1)[0]
    return label_encoder.inverse_transform([pred])[0]

def process_feedback():
    try:
        sheet = client.open("Feedback Form Responses").sheet1
        data = pd.DataFrame(sheet.get_all_records())
        for index, row in data.iterrows():
            cursor.execute("SELECT * FROM feedback WHERE email=%s AND feedback=%s", (row['Email'], row['Feedback']))
            if cursor.fetchone() is None:
                cursor.execute("""
                    INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (row['Name'], row['Email'], row['Feedback'], row['Timestamp'], None, False))
                conn.commit()
                logging.info(f"Inserted feedback from {row['Name']}")
                print(f"Inserted feedback from {row['Name']}")
        cursor.execute("SELECT id, email, feedback FROM feedback WHERE response_sent=False")
        new_feedbacks = cursor.fetchall()
        for feedback_id, email, text in new_feedbacks:
            category = classify_feedback(text)
            cursor.execute("UPDATE feedback SET category=%s WHERE id=%s", (category, feedback_id))
            conn.commit()
            send_email(email, category)
            cursor.execute("UPDATE feedback SET response_sent=True WHERE id=%s", (feedback_id,))
            conn.commit()
            logging.info(f"Processed and emailed feedback ID {feedback_id}")
            print(f"Processed feedback ID {feedback_id}")
        print("✅ Cycle completed.")
        logging.info("Cycle completed.")
    except Exception as e:
        logging.exception(f"Error in process_feedback: {e}")
        print(f"❌ Error in process_feedback: {e}")

if __name__ == "__main__":
    while True:
        process_feedback()
        time.sleep(300)  # every 5 minutes

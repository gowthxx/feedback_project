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
import joblib
from sklearn.preprocessing import LabelEncoder
import re
import nltk
from nltk.corpus import stopwords
import smtplib
from email.mime.text import MIMEText
import logging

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

# ---------------- ML Models ----------------
logging.info("Loading models...")
# try load sklearn TF-IDF + SVM model (preferred)
svm_model = None
tfidf_vect = None
svm_label_encoder = None
if os.path.exists('models/svm_tfidf.joblib') and os.path.exists('models/tfidf_vectorizer.joblib'):
    try:
        tfidf_vect = joblib.load('models/tfidf_vectorizer.joblib')
        svm_model = joblib.load('models/svm_tfidf.joblib')
        svm_label_encoder = joblib.load('models/label_encoder.joblib')
        logging.info('Loaded SVM TF-IDF model and vectorizer')
    except Exception:
        logging.exception('Failed to load SVM TF-IDF model; will fall back to Keras model')

# fallback to Keras model if SVM not available
keras_model = None
tokenizer = None
label_encoder = None
if svm_model is None:
    try:
        keras_model = load_model("ml_model/feedback_model.h5")
        with open("ml_model/tokenizer.pickle", "rb") as f:
            tokenizer = pickle.load(f)
        # NOTE: label encoders for SVM are saved under models/; Keras label encoder is loaded below if needed
        logging.info('Loaded Keras model and tokenizer')
    except Exception:
        logging.exception('Failed to load fallback Keras model')
with open("ml_model/label_encoder.pickle", "rb") as f:
    label_encoder = pickle.load(f)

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
    except Exception as e:
        logging.exception(f"Failed to send email to {to_email}: {e}")
        print(f"❌ Failed to send email to {to_email}: {e}")

def classify_feedback(text):
    text_raw = str(text)
    text = text_raw.lower()
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
    text = ' '.join([w for w in text.split() if w not in stop_words])

    # Rule-based keyword classifier for common short phrases
    NEGATIVE_KEYWORDS = ['issue', 'problem', 'bad', 'slow', 'disconnect', 'disconnecting', 'drop',
                        'fail', 'error', 'broken', 'not working', 'down', 'crash', 'delay', 'lag']
    POSITIVE_KEYWORDS = ['good', 'great', 'excellent', 'perfect', 'satisfied', 'happy', 'fast', 'quick',
                        'smooth', 'helpful', 'polite', 'affordable', 'consistent', 'enjoy']

    # Check negative keywords
    if any(kw in text for kw in NEGATIVE_KEYWORDS):
        return 'Negative'
    
    # Check positive keywords
    if any(kw in text for kw in POSITIVE_KEYWORDS):
        return 'Positive'

    # Prefer SVM TF-IDF if available
    if svm_model is not None and tfidf_vect is not None:
        try:
            vec = tfidf_vect.transform([text])
            pred = svm_model.predict(vec)[0]
            if svm_label_encoder is not None:
                return svm_label_encoder.inverse_transform([pred])[0]
            else:
                # If label encoder not present, try to map numeric to string safely
                return str(pred)
        except Exception:
            logging.exception('SVM prediction failed, falling back to Keras')

    # Fallback to Keras model if available
    if keras_model is not None and tokenizer is not None and label_encoder is not None:
        try:
            seq = tokenizer.texts_to_sequences([text])
            pad_seq = pad_sequences(seq, maxlen=100, padding='post')
            pred = np.argmax(keras_model.predict(pad_seq), axis=-1)[0]
            return label_encoder.inverse_transform([pred])[0]
        except Exception:
            logging.exception('Keras prediction failed')

    # Final fallback
    return 'Neutral'

# ---------------- Processing ----------------
def process_all():
    sheet = client.open("Feedback Form Responses").sheet1
    data = pd.DataFrame(sheet.get_all_records())
    print("Sheet columns:", data.columns.tolist())
    print("Number of rows in sheet:", len(data))
    
    # Detect column names (case-insensitive, substring matching)
    def find_col(candidates):
        lc_cols = {col.lower(): col for col in data.columns}
        for cand in candidates:
            if cand.lower() in lc_cols:
                return lc_cols[cand.lower()]
            for col in data.columns:
                if cand.lower() in col.lower():
                    return col
        return None
    
    email_key = find_col(['Email address', 'Email', 'email'])
    name_key = find_col(['Name', 'name', 'your name'])
    feedback_key = find_col(['Thank you', 'Feedback', 'feedback', 'comments'])
    timestamp_key = find_col(['Timestamp', 'timestamp', 'time', 'submitted'])
    
    print(f"Detected columns -> Email: {email_key}, Name: {name_key}, Feedback: {feedback_key}, Timestamp: {timestamp_key}")
    
    for index, row in data.iterrows():
        try:
            print(f"Processing row {index}: {row.to_dict()}")
            if email_key and feedback_key:
                print(f"Checking for duplicate: email={row[email_key]}, feedback={row[feedback_key]}")
                cursor.execute("SELECT * FROM feedback WHERE email=%s AND feedback=%s", (row[email_key], row[feedback_key]))
                if cursor.fetchone() is None:
                    if name_key and timestamp_key:
                        cursor.execute("""
                            INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (row[name_key], row[email_key], row[feedback_key], row[timestamp_key], None, False))
                    else:
                        cursor.execute("""
                            INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, ('Unknown', row[email_key], row[feedback_key], 'Unknown', None, False))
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
        send_email(email, category)
        cursor.execute("UPDATE feedback SET response_sent=True WHERE id=%s", (feedback_id,))
        conn.commit()
        print(f"Marked response_sent=True for ID {feedback_id}")
        logging.info(f"Marked response_sent=True for ID {feedback_id}")
    print("✅ Cycle completed.")
    logging.info("Cycle completed.")

if __name__ == "__main__":
    process_all()

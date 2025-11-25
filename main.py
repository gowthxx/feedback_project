import gspread
from oauth2client.service_account import ServiceAccountCredentials
import psycopg2
import pandas as pd
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
import numpy as np
import smtplib
from email.mime.text import MIMEText

# ------------------------
# 1. Connect to Google Sheet
# ------------------------
print("📥 Fetching Google Sheet data...")
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("creds/credentials.json", scope)
client = gspread.authorize(creds)
sheet = client.open("Feedback Form Responses").sheet1
records = sheet.get_all_records()
df = pd.DataFrame(records)
print("✅ Data fetched successfully!")

# ------------------------
# 2. Connect to PostgreSQL
# ------------------------
print("🗃️ Connecting to PostgreSQL...")
conn = psycopg2.connect(
    host="localhost",
    database="feedbackdb",
    user="postgres",
    password="your_password",
    port="5432"
)
cur = conn.cursor()

for _, row in df.iterrows():
    cur.execute(
        "INSERT INTO feedback (name, email, feedback, timestamp) VALUES (%s, %s, %s, %s)",
        (row['Name'], row['Email'], row['Feedback'], row['Timestamp'])
    )
conn.commit()
print("✅ Data stored in PostgreSQL!")

# ------------------------
# 3. Load Trained Model
# ------------------------
model = load_model("ml_model/feedback_model.h5")
tokenizer = Tokenizer(num_words=5000, oov_token='<OOV>')

def classify_feedback(text):
    seq = tokenizer.texts_to_sequences([text])
    pad = pad_sequences(seq, maxlen=100, padding='post')
    pred = np.argmax(model.predict(pad), axis=-1)[0]
    labels = ["Positive", "Negative", "Suggestion"]
    return labels[pred]

# ------------------------
# 4. Send Auto Email
# ------------------------
def send_email(to_email, category):
    responses = {
        "Positive": "Thank you for your kind feedback!",
        "Negative": "We’re sorry for the inconvenience. We’ll fix it soon.",
        "Suggestion": "Thank you for your valuable suggestion!"
    }
    message = responses.get(category, "Thank you for your feedback.")
    sender = "gowtham4835@gmail.com"
    password = " jebo vuea gwzd xnxn"
    msg = MIMEText(message)
    msg["Subject"] = "Feedback Acknowledgment"
    msg["From"] = sender
    msg["To"] = to_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)
    print(f"📧 Sent email to {to_email} ({category})")

# ------------------------
# 5. Process Feedback
# ------------------------
for _, row in df.iterrows():
    text = row['Feedback']
    email = row['Email']
    category = classify_feedback(text)
    send_email(email, category)

cur.close()
conn.close()
print("✅ Process completed successfully!")

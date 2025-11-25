"""
Analyze negative feedback and send appropriate responses based on feedback_dataset.csv patterns.
For each negative feedback, find similar feedback in the dataset and send relevant response.
"""
import os
import pandas as pd
import psycopg2
import smtplib
from email.mime.text import MIMEText
import logging

# ===== CONFIG =====
DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

SMTP_SENDER = os.environ.get('SMTP_SENDER', 'gowthaman022004@gmail.com')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', 'bbzq cnax prma poin')

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/analyze_and_respond.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

# ===== LOAD DATA =====
try:
    feedback_df = pd.read_csv("data/feedback_dataset.csv")
    response_df = pd.read_csv("data/response_dataset.csv")
    print(f"Loaded feedback_dataset.csv: {len(feedback_df)} rows")
    print(f"Loaded response_dataset.csv: {len(response_df)} rows\n")
except Exception as e:
    print(f"Error loading datasets: {e}")
    logging.error(f"Failed to load datasets: {e}")
    exit(1)

def find_similar_feedback(feedback_text, top_n=3):
    """Find similar feedback in feedback_dataset.csv"""
    if feedback_df.empty:
        return None
    
    text_lower = feedback_text.lower()
    scores = []
    
    for idx, row in feedback_df.iterrows():
        similar_text = str(row.get('feedback', '')).lower()
        
        # Simple similarity: count matching words
        feedback_words = set(text_lower.split())
        similar_words = set(similar_text.split())
        common_words = feedback_words & similar_words
        
        if len(common_words) > 0:
            similarity_score = len(common_words) / max(len(feedback_words), len(similar_words))
            scores.append((idx, similarity_score, row))
    
    if not scores:
        return None
    
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:top_n]

def get_best_response(feedback_text, category='Negative'):
    """Get the best response based on feedback analysis"""
    # First try to find similar feedback
    similar = find_similar_feedback(feedback_text)
    
    if similar:
        print(f"Found {len(similar)} similar feedback entries")
        for idx, score, row in similar:
            print(f"  Similarity: {score:.2f} - {row.get('feedback', '')[:50]}...")
    
    # Get response for the category
    response_row = response_df[response_df['category'] == category]
    if not response_row.empty:
        return response_row['auto_response'].values[0]
    
    # Fallback response
    return "Thank you for your feedback. We appreciate your input and will work to improve."

def send_email(to_email, feedback_text, category):
    """Send analyzed response email"""
    response_msg = get_best_response(feedback_text, category)
    
    msg = MIMEText(response_msg)
    msg["Subject"] = "Response to Your Feedback"
    msg["From"] = SMTP_SENDER
    msg["To"] = to_email
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SMTP_SENDER, SMTP_PASSWORD)
            server.send_message(msg)
        logging.info(f"Email sent to {to_email} with analyzed response")
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        logging.exception(f"Failed to send email to {to_email}: {e}")
        print(f"Failed to send email to {to_email}: {e}")
        return False

# ===== MAIN =====
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Get all negative feedback that hasn't been responded to
cur.execute("""
    SELECT id, name, email, feedback, category, response_sent
    FROM feedback
    WHERE category = 'Negative' AND response_sent = False
    ORDER BY id DESC
""")

pending_negatives = cur.fetchall()
print(f"\n{'='*80}")
print(f"Found {len(pending_negatives)} negative feedback without responses")
print(f"{'='*80}\n")

sent_count = 0
for entry_id, name, email, feedback, category, _ in pending_negatives:
    print(f"Processing ID {entry_id}: {name} ({email})")
    print(f"Feedback: {feedback}\n")
    
    # Send analyzed response
    success = send_email(email, feedback, category)
    
    if success:
        # Update database
        cur.execute("UPDATE feedback SET response_sent=True WHERE id=%s", (entry_id,))
        conn.commit()
        print(f"Marked ID {entry_id} as response_sent=True\n")
        sent_count += 1
    else:
        print(f"Failed to send response for ID {entry_id}\n")

# ===== REPORT =====
print(f"{'='*80}")
print(f"COMPLETED: Sent {sent_count} responses to negative feedback")
print(f"{'='*80}")

cur.close()
conn.close()

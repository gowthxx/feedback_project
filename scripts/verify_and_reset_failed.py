"""
Verify email sends and reset response_sent for entries that failed.
This helps fix the issue where response_sent=True but email never arrived.
"""
import os
import psycopg2
import smtplib
from email.mime.text import MIMEText
import pandas as pd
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
    filename="logs/verify_sends.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

# ===== LOAD RESPONSES =====
response_df = pd.read_csv("data/response_dataset.csv")

def send_test_email(to_email, feedback_category):
    """Test if email can actually be sent."""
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
        return True, None
    except Exception as e:
        return False, str(e)

# ===== MAIN =====
conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

# Get all entries marked as sent
cur.execute("""
    SELECT id, name, email, feedback, category, response_sent
    FROM feedback
    WHERE response_sent = True
    ORDER BY id DESC
""")

sent_entries = cur.fetchall()
print(f"\n{'='*80}")
print(f"Checking {len(sent_entries)} entries marked as 'response_sent=True'")
print(f"{'='*80}\n")

failed_count = 0
success_count = 0
failed_ids = []

for entry_id, name, email, feedback, category, _ in sent_entries:
    print(f"ID {entry_id}: {name} ({email})")
    print(f"  Category: {category}")
    print(f"  Feedback: {feedback[:60]}...")
    
    # Try to send email
    success, error = send_test_email(email, category)
    
    if success:
        print(f"  [OK] Email SENT successfully\n")
        success_count += 1
        logging.info(f"ID {entry_id}: Email sent successfully to {email}")
    else:
        print(f"  [FAIL] Email FAILED: {error}\n")
        failed_count += 1
        failed_ids.append(entry_id)
        logging.warning(f"ID {entry_id}: Email failed to {email}: {error}")

# ===== REPORT =====
print(f"{'='*80}")
print(f"REPORT:")
print(f"  [OK] Successfully sent: {success_count}")
print(f"  [FAIL] Failed to send: {failed_count}")
print(f"{'='*80}\n")

if failed_ids:
    print(f"[FAIL] Failed to send to IDs: {failed_ids}")
    print(f"\nResetting these to response_sent=False for retry...\n")
    
    for fid in failed_ids:
        cur.execute("UPDATE feedback SET response_sent=False WHERE id=%s", (fid,))
        conn.commit()
        print(f"  ID {fid}: Reset to response_sent=False")
    
    logging.info(f"Reset {failed_count} entries to response_sent=False: {failed_ids}")
    print(f"\n[OK] Done! Run 'python process_sheet.py' to retry sending to these entries.")
else:
    print(f"[OK] All emails appear to have been sent successfully!")
    logging.info("All entries verified as sent successfully")

cur.close()
conn.close()

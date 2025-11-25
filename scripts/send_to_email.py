import os
import sys
import pandas as pd
import smtplib
from email.mime.text import MIMEText

if len(sys.argv) < 3:
    print('Usage: send_to_email.py <email> <category>')
    sys.exit(1)

to_email = sys.argv[1]
category = sys.argv[2]

resp_df = pd.read_csv('data/response_dataset.csv')
row = resp_df[resp_df['category'] == category]
message = row['auto_response'].values[0] if not row.empty else 'Thank you for your feedback.'

sender = os.environ.get('SMTP_SENDER', 'gowtham4835@gmail.com')
password = os.environ.get('SMTP_PASSWORD')
if not password:
    print('Set SMTP_PASSWORD environment variable (app password) before running')
    sys.exit(1)

msg = MIMEText(message)
msg['Subject'] = 'Acknowledgment: Feedback Received'
msg['From'] = sender
msg['To'] = to_email

try:
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
        server.login(sender, password)
        server.send_message(msg)
    print('Email sent to', to_email)
except Exception as e:
    print('Failed to send:', e)
    sys.exit(2)

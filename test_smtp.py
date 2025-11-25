# feedback_project/test_smtp.py
import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr

SMTP_SENDER = "gowtham4835.com"
SMTP_PASSWORD = "jebo vuea gwzd xnxn"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465

def test_send(to_email):
    msg = MIMEText("SMTP test message from Feedback System", "plain", "utf-8")
    msg["Subject"] = "SMTP Test"
    msg["From"] = formataddr(("Test Sender", SMTP_SENDER))
    msg["To"] = to_email
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
        server.login(SMTP_SENDER, SMTP_PASSWORD)
        server.send_message(msg)
    print("Sent test message to", to_email)

if __name__ == "__main__":
    test_send("your_personal_email@example.com")  # replace with a real working email

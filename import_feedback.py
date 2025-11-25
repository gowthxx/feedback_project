import psycopg2
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# Database connection
conn = psycopg2.connect(
    host="localhost",
    database="feedbackdb",
    user="postgres",
    password="5432"
)
cursor = conn.cursor()

# Google Sheets authentication
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name("C:\Users\pradh\feedback_project\creds\credentials.json", scope)
client = gspread.authorize(creds)

# Open the Google Sheet
sheet = client.open_by_url("https://docs.google.com/spreadsheets/d/1AzOeOWoHXhY_7OVia_z7x8MRjTE50T4WSpCe1TvnhyE/edit?resourcekey=&gid=77141471#gid=77141471").sheet1

# Fetch all records
records = sheet.get_all_records()

# Insert records into PostgreSQL
for record in records:
    cursor.execute("""
        INSERT INTO feedback (name, email, feedback, timestamp, category, response_sent)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        record['Name'],
        record['Email'],
        record['Feedback'],
        record['Timestamp'],
        record['Category'],
        False
    ))

conn.commit()
cursor.close()
conn.close()

print("✅ Data imported successfully!")

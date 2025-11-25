import os
import psycopg2
from psycopg2 import sql

try:
    # Step 3: Connect to PostgreSQL
    conn = psycopg2.connect(
        host="localhost",         # usually localhost
        database="feedbackdb",    # your database name
        user="postgresgag",          # your PostgreSQL username
    password=os.environ.get('DB_PASSWORD', 'newpassword123')  # the password you set
    )
    cursor = conn.cursor()
    print("✅ Connected to PostgreSQL successfully!")

    # Step 4: Create table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255),
            email VARCHAR(255),
            feedback TEXT,
            timestamp TIMESTAMP,
            category VARCHAR(255),
            response_sent BOOLEAN DEFAULT FALSE
        )
    """)
    conn.commit()
    print("✅ Table created or already exists!")

    # Add missing columns if they don't exist
    cursor.execute("""
        ALTER TABLE feedback ADD COLUMN IF NOT EXISTS response_text TEXT;
    """)
    cursor.execute("""
        ALTER TABLE feedback ADD COLUMN IF NOT EXISTS processed_at TIMESTAMP;
    """)
    conn.commit()
    print("✅ Missing columns added if needed.")

    # Step 5: Insert sample data
    cursor.execute("""
        INSERT INTO feedback (name, email, feedback, timestamp, category)
        VALUES (%s, %s, %s, %s, %s)
    """, ("Gowtham", "gowtham4835@gmail.com", "Great service!", "2025-10-09 20:00", "Positive"))
    conn.commit()
    print("✅ Data inserted successfully!")

    # Step 6: Fetch and display data
    cursor.execute("SELECT * FROM feedback")
    rows = cursor.fetchall()
    print("\n📄 Feedback Table Data:")
    for row in rows:
        print(row)

except Exception as e:
    print("❌ Error:")
    print(e)

finally:
    # Close cursor and connection
    if cursor:
        cursor.close()
    if conn:
        conn.close()
    print("\n✅ Connection closed")

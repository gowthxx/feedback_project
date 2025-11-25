from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
import os
import subprocess

DB_CONFIG = {
    "host": "localhost",
    "database": "feedbackdb",
    "user": "postgres",
    "password": os.environ.get('DB_PASSWORD', 'newpassword123'),
    "port": 5432
}

conn = psycopg2.connect(**DB_CONFIG)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/feedbacks")
def get_feedbacks(limit: int = 100, offset: int = 0):
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, email, feedback, timestamp, category, response_sent "
        "FROM feedback ORDER BY id DESC LIMIT %s OFFSET %s", 
        (limit, offset)
    )
    rows = cur.fetchall()
    cols = ["id","name","email","feedback","timestamp","category","response_sent"]
    return {"count": len(rows), "results": [dict(zip(cols, r)) for r in rows]}

@app.post("/process")
def trigger_processing():
    try:
        subprocess.check_call(["python", "process_sheet.py"], cwd=os.getcwd())
        return {"status": "ok", "message": "Processing triggered"}
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def home():
    return {"message": "Feedback API is running. Use /docs for API docs."}

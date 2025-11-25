# Feedback Analyzer Project Setup Guide

This project automates feedback processing: Users submit via Google Form (stored in Google Sheets), data is synced to PostgreSQL, classified using a trained RNN (LSTM) model, and automated responses are sent via SMTP (Gmail).

Follow these steps to set up and run the project.

## 1. Prerequisites
- Python 3.8+ installed.
- Git (optional, for version control).
- Node.js (if using the React dashboard).

## 2. Install Dependencies
Run the following command in the project root (`c:/Users/pradh/feedback_project`):
```
pip install -r requirements.txt
```
This installs libraries like pandas, tensorflow, psycopg2, gspread, oauth2client, scikit-learn, nltk, smtplib, etc.

Note: For psycopg2 on Windows, you may need to install PostgreSQL development headers or use `pip install psycopg2-binary`.

## 3. Set Up PostgreSQL Database
1. Download and install PostgreSQL from [postgresql.org](https://www.postgresql.org/download/windows/). Use the installer for Windows.
2. During installation, set a superuser password (e.g., `password123`). Remember this.
3. Open pgAdmin (installed with PostgreSQL) or use `psql` command line.
4. Create a new database:
   - Connect as user `postgres`.
   - Run: `CREATE DATABASE feedbackdb;`
5. Update database credentials in scripts (or use environment variables for security):
   - Set environment variable `DB_PASSWORD=your_postgres_password` (e.g., `password123`).
   - In `full_feedback_pipeline.py` and `db_connect.py`, update the connection to use `os.environ.get('DB_PASSWORD', 'default_password')`.

## 4. Train or Verify the RNN Model
The model classifies feedback into categories (e.g., Positive, Negative) using Bidirectional LSTM.

- Check if models exist in `models/` (rnn_feedback_model.h5, tokenizer.pkl, label_encoder.pkl). If present, skip to next step.
- If missing, generate or use provided datasets in `data/` (feedback_dataset.csv for training, response_dataset.csv for auto-responses).
- Run training:
  ```
  python train_model.py
  ```
  This trains on `data/feedback_dataset.csv` (columns: feedback_text, category) and saves to `models/`.

Note: If you have custom data, update `data/feedback_dataset.csv` with columns `feedback_text` and `category`.

## 5. Set Up Google Form and Sheets Integration
1. Create a Google Form:
   - Go to [forms.google.com](https://forms.google.com).
   - Create a new form titled "Feedback Form".
   - Add fields: Name (Short answer), Email (Short answer), Feedback (Paragraph).
   - Go to Responses > Link to Sheets > Create a new spreadsheet named "Feedback Form Responses".
   - The sheet will have columns: Timestamp, Name, Email, Feedback.

2. Enable Google Sheets API:
   - Go to [Google Cloud Console](https://console.cloud.google.com).
   - Create a new project (e.g., "Feedback Analyzer").
   - Enable APIs: Google Sheets API and Google Drive API.
   - Create credentials: Service Account > Create Service Account > Grant Editor role > Create Key (JSON) > Download as `credentials.json`.
   - Place the JSON file in `creds/credentials.json`.

3. Share the Sheet:
   - Open the "Feedback Form Responses" sheet.
   - Share with the service account email (found in the JSON file, e.g., `your-service@project.iam.gserviceaccount.com`) with Editor access.

## 6. Set Up SMTP for Email Responses
- Use Gmail for sending automated responses.
1. Enable 2-Factor Authentication (2FA) on your Gmail account (`gowtham4835@gmail.com`).
2. Generate an App Password:
   - Go to Google Account > Security > App passwords.
   - Select "Mail" and "Other" (name it "Feedback Bot").
   - Generate and copy the 16-character password.
3. Set environment variable:
   ```
   set SMTP_PASSWORD=your_16_char_app_password
   ```
   (On Windows; use `export` on Linux/Mac.)
- The script uses `os.environ.get('SMTP_PASSWORD', 'fallback')` for security. Update sender email if needed.

## 7. Initialize Database
Run the setup script to create the `feedback` table:
```
python db_connect.py
```
- This connects to PostgreSQL, creates the table with columns: id, name, email, feedback, timestamp, category, response_sent.
- If connection fails, update password in `db_connect.py` to match your PostgreSQL setup.
- Sample data will be inserted for testing.

## 8. Run the Full Pipeline
The main script `full_feedback_pipeline.py` runs in a loop (checks Sheets every 5 minutes):
```
python full_feedback_pipeline.py
```
- It pulls new rows from the Google Sheet.
- Inserts unprocessed feedback into PostgreSQL.
- Classifies using the RNN model.
- Sends an email response based on category (using `data/response_dataset.csv` for templates).
- Marks as processed.

To stop: Press Ctrl+C.

For daemon/background running, use `process_sheet_daemon.py` or tools like `nohup`/`pm2`.

## 9. Test the System
1. Submit a test response via the Google Form.
2. Wait 5 minutes (or reduce `time.sleep(300)` for testing).
3. Check PostgreSQL: Run `psql -d feedbackdb -c "SELECT * FROM feedback;"` to see classified data.
4. Verify email receipt.
5. Check logs: Console output or `logs/process_sheet.log` (if using process_sheet.py).

## 10. Run the FastAPI Backend
To serve the API for the dashboard:
1. Install FastAPI if not in requirements.txt: `pip install fastapi uvicorn`.
2. Run the API: `uvicorn api:app --reload --host 0.0.0.0 --port 8000`.
3. API docs at http://localhost:8000/docs.

## 11. Run the React Dashboard
For visualizing feedback:
1. Navigate to `feedback-dashboard/`.
2. Install deps: `npm install`.
3. Run: `npm start`.
4. Open http://localhost:3000.
- The dashboard fetches feedbacks from the API and allows triggering processing.

## Troubleshooting
- **Google Auth Error**: Ensure creds.json is correct and Sheet is shared.
- **DB Connection Error**: Verify PostgreSQL is running, DB exists, credentials match.
- **Model Loading Error**: Run `train_model.py` and check paths.
- **SMTP Error**: Confirm app password and 2FA.
- **NLTK Download**: Run once; downloads stopwords.
- **Dependencies**: If TensorFlow issues, use `pip install tensorflow-cpu` for lighter install.

## Security Notes
- Never commit credentials.json or passwords to Git.
- Use environment variables for secrets.
- For production, use Docker, secure DB (e.g., SSL), and rate-limit emails.

Project is now ready! Submit feedback via the form to test the end-to-end flow.

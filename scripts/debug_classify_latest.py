import os
import re
import psycopg2
import joblib
import pickle
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

DB_CONFIG = {
    'host': 'localhost',
    'database': 'feedbackdb',
    'user': 'postgres',
    'password': os.environ.get('DB_PASSWORD', 'newpassword123'),
    'port': 5432
}

def clean_text(s):
    s = str(s).lower()
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT id, name, email, feedback, category, response_sent, timestamp FROM feedback ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    if not row:
        print('No rows in feedback table')
        return
    fid, name, email, feedback, stored_cat, sent, ts = row
    print('DB latest row:')
    print('ID:', fid)
    print('Name:', name)
    print('Email:', email)
    print('Timestamp:', ts)
    print('Stored category:', stored_cat, 'Response sent:', sent)
    print('Feedback text:')
    print(feedback)

    text = clean_text(feedback)

    # Try SVM TF-IDF
    svm_pred = None
    if os.path.exists('models/tfidf_vectorizer.joblib') and os.path.exists('models/svm_tfidf.joblib'):
        try:
            vect = joblib.load('models/tfidf_vectorizer.joblib')
            clf = joblib.load('models/svm_tfidf.joblib')
            le = joblib.load('models/label_encoder.joblib')
            vec = vect.transform([text])
            pred = clf.predict(vec)[0]
            svm_pred = le.inverse_transform([pred])[0]
            print('\nSVM TF-IDF prediction:', svm_pred)
        except Exception as e:
            print('\nSVM prediction error:', e)

    # Try Keras fallback
    try:
        keras_model = load_model('ml_model/feedback_model.h5')
        with open('ml_model/tokenizer.pickle','rb') as f:
            tokenizer = pickle.load(f)
        with open('ml_model/label_encoder.pickle','rb') as f:
            kele = pickle.load(f)
        seq = tokenizer.texts_to_sequences([text])
        pad = pad_sequences(seq, maxlen=100, padding='post')
        pred = np.argmax(keras_model.predict(pad), axis=-1)[0]
        kpred = kele.inverse_transform([pred])[0]
        print('Keras model prediction:', kpred)
    except Exception as e:
        print('Keras prediction error:', e)

    cur.close()
    conn.close()

if __name__ == '__main__':
    main()

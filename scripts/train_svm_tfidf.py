import os
import re
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score


def clean_text(s):
    s = str(s).lower()
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def main():
    os.makedirs('models', exist_ok=True)
    df = pd.read_csv('data/feedback_dataset.csv')
    df = df.dropna(subset=['feedback_text', 'category'])
    df['text'] = df['feedback_text'].apply(clean_text)

    X = df['text'].values
    y = df['category'].values

    le = LabelEncoder()
    y_enc = le.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(X, y_enc, test_size=0.2, random_state=42, stratify=y_enc)

    vect = TfidfVectorizer(max_features=20000, ngram_range=(1,2), stop_words='english')
    X_train_t = vect.fit_transform(X_train)
    X_test_t = vect.transform(X_test)

    print('Training LinearSVC...')
    clf = LinearSVC(class_weight='balanced', random_state=42)
    clf.fit(X_train_t, y_train)

    preds = clf.predict(X_test_t)
    print('Accuracy:', accuracy_score(y_test, preds))
    print('Classification report:\n', classification_report(y_test, preds, target_names=le.classes_))

    joblib.dump(vect, 'models/tfidf_vectorizer.joblib')
    joblib.dump(clf, 'models/svm_tfidf.joblib')
    joblib.dump(le, 'models/label_encoder.joblib')

    print('Saved vectorizer, classifier, and label encoder to models/')


if __name__ == '__main__':
    main()

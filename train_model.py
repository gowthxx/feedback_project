# train_model.py
import os
import re
import pickle
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout, Bidirectional
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

# SETTINGS
DATA_PATH = "data/feedback.csv"
MODEL_DIR = "ml_model"
os.makedirs(MODEL_DIR, exist_ok=True)
MAX_VOCAB = 10000
MAX_LEN = 100
EMB_DIM = 128
BATCH = 256
EPOCHS = 6
TEST_SIZE = 0.2
RANDOM_STATE = 42

def clean_text(text):
    if pd.isna(text):
        return ""
    text = text.lower()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def main():
    print("Loading dataset...")
    df = pd.read_csv(DATA_PATH)
    # Expect columns: feedback_id, feedback_text, category
    if "feedback_text" not in df.columns:
        raise RuntimeError("feedback_dataset.csv must contain feedback_text column")

    df['feedback_text'] = df['feedback_text'].astype(str).apply(clean_text)
    df = df.sample(frac=1, random_state=RANDOM_STATE).reset_index(drop=True)  # shuffle

    # Encode labels
    le = LabelEncoder()
    y = le.fit_transform(df['category'])
    labels = list(le.classes_)
    print("Labels:", labels)

    # Tokenize
    tokenizer = Tokenizer(num_words=MAX_VOCAB, oov_token="<OOV>")
    tokenizer.fit_on_texts(df['feedback_text'].tolist())
    seqs = tokenizer.texts_to_sequences(df['feedback_text'].tolist())
    X = pad_sequences(seqs, maxlen=MAX_LEN, padding="post", truncating="post")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y)

    print("Shape:", X_train.shape, X_test.shape)

    # Build model (Bidirectional LSTM)
    model = Sequential([
        Embedding(MAX_VOCAB, EMB_DIM, input_length=MAX_LEN),
        Bidirectional(LSTM(128, return_sequences=True)),
        Dropout(0.4),
        LSTM(64),
        Dropout(0.4),
        Dense(64, activation="relu"),
        Dropout(0.3),
        Dense(len(labels), activation="softmax")
    ])
    model.compile(loss="sparse_categorical_crossentropy", optimizer="adam", metrics=["accuracy"])
    model.summary()

    # Callbacks
    ckpt_path = os.path.join(MODEL_DIR, "feedback_model.h5")
    checkpoint = ModelCheckpoint(ckpt_path, monitor="val_accuracy", save_best_only=True, verbose=1)
    es = EarlyStopping(monitor="val_loss", patience=2, restore_best_weights=True)

    print("Training...")
    model.fit(
        X_train, y_train,
        validation_split=0.1,
        epochs=EPOCHS,
        batch_size=BATCH,
        callbacks=[checkpoint, es]
    )

    # Evaluate
    print("Evaluating on test set...")
    preds = np.argmax(model.predict(X_test), axis=1)
    acc = accuracy_score(y_test, preds)
    print("Test accuracy:", acc)
    print(classification_report(y_test, preds, target_names=labels))

    # Save tokenizer + label encoder
    with open(os.path.join(MODEL_DIR, "tokenizer.pickle"), "wb") as f:
        pickle.dump(tokenizer, f)
    with open(os.path.join(MODEL_DIR, "label_encoder.pickle"), "wb") as f:
        pickle.dump(le, f)

    print("Saved model and tokenizer to", MODEL_DIR)

if __name__ == "__main__":
    main()

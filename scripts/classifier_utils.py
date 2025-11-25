import os
import pickle
import re
import numpy as np

# Lazy load
_model = None
_tokenizer = None
_label_encoder = None

NEGATIVE_KEYWORDS = [
    'bad', 'disconnect', 'disconnected', 'disconnecting',
    'slow', 'not working', 'won\'t connect', 'cannot connect', 'cant connect', 'down', 'drop', 'drops', 'unstable', 'network issue', 'internet down', 'no wifi', 'no internet'
]

POSITIVE_KEYWORDS = [
    'good', 'great', 'excellent', 'amazing', 'awesome', 'fantastic', 'wonderful', 'perfect', 'best', 'love', 'likes', 'enjoyed', 'happy'
]

def _load_resources():
    global _model, _tokenizer, _label_encoder
    if _model is None:
        from tensorflow.keras.models import load_model
        _model = load_model(os.path.join('ml_model','feedback_model.h5'))
    if _tokenizer is None:
        with open(os.path.join('ml_model','tokenizer.pickle'), 'rb') as f:
            _tokenizer = pickle.load(f)
    if _label_encoder is None:
        with open(os.path.join('ml_model','label_encoder.pickle'), 'rb') as f:
            _label_encoder = pickle.load(f)


def _keyword_override(text: str):
    if not text:
        return None
    t = text.lower()
    
    # First check if there's a clear positive context (good, great, etc. + topic)
    has_positive = any(kw in t for kw in POSITIVE_KEYWORDS)
    has_negative = any(kw in t for kw in NEGATIVE_KEYWORDS)
    
    # If both positive and negative, negative wins (safety)
    if has_negative:
        return 'Negative'
    
    if has_positive:
        return 'Positive'
    
    return None


def classify_text(text: str):
    """Return predicted category string. First apply keyword overrides, then model."""
    # rule-based override
    override = _keyword_override(text)
    if override:
        return override

    _load_resources()
    # basic preprocessing similar to original code
    try:
        seq = _tokenizer.texts_to_sequences([str(text).lower()])
    except Exception:
        seq = _tokenizer.texts_to_sequences([str(text)])
    from tensorflow.keras.preprocessing.sequence import pad_sequences
    pad = pad_sequences(seq, maxlen=100, padding='post')
    pred = np.argmax(_model.predict(pad), axis=-1)[0]
    return _label_encoder.inverse_transform([pred])[0]

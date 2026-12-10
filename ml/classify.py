"""
Loads the trained classifier + vectorizer (once, cached) and classifies
new document text.

Used by backend/routers.py on every /api/documents/upload call.
"""

import joblib

from ml.preprocessing import MODEL_PATH, VECTORIZER_PATH

_model = None
_vectorizer = None


class ModelNotTrainedError(RuntimeError):
    pass


def _load():
    global _model, _vectorizer
    if _model is not None and _vectorizer is not None:
        return

    if not MODEL_PATH.exists() or not VECTORIZER_PATH.exists():
        raise ModelNotTrainedError(
            "No trained model found. Run `python -m ml.train` first "
            "(after `python -m data.generate_dataset` if the dataset doesn't exist yet)."
        )

    _model = joblib.load(MODEL_PATH)
    _vectorizer = joblib.load(VECTORIZER_PATH)


def classify_text(text: str) -> dict:
    """Returns {"category": str, "confidence": float} for a piece of extracted
    document text. Confidence is the model's predicted probability for the
    winning class (0-1 range)."""
    _load()

    if not text or not text.strip():
        return {"category": "Other Mining Documents", "confidence": 0.0}

    vec = _vectorizer.transform([text])
    probabilities = _model.predict_proba(vec)[0]
    best_idx = probabilities.argmax()

    return {
        "category": _model.classes_[best_idx],
        "confidence": round(float(probabilities[best_idx]), 4),
    }


def reload_model():
    """Call this after retraining so a running server picks up the new model
    without needing a restart."""
    global _model, _vectorizer
    _model = None
    _vectorizer = None
    _load()

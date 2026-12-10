"""
Trains the document classifier: TF-IDF vectorizer + Logistic Regression.

Run:
    python -m ml.train

Saves classifier.joblib + vectorizer.joblib to ml/saved_model/, and writes
training_info.json with real metrics (not placeholders) that
GET /api/training/status serves to the frontend.
"""

import json
from datetime import datetime, timezone

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

from ml.preprocessing import (
    prepare, MODEL_DIR, MODEL_PATH, VECTORIZER_PATH, TRAINING_INFO_PATH
)


def train():
    Xtr, Xte, ytr, yte = prepare()

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,          # ignore ultra-rare terms -- reduces overfitting on a small dataset
        max_features=4000,
    )
    Xtr_vec = vectorizer.fit_transform(Xtr)
    Xte_vec = vectorizer.transform(Xte)

    model = LogisticRegression(max_iter=2000, random_state=42)
    model.fit(Xtr_vec, ytr)

    test_predictions = model.predict(Xte_vec)
    accuracy = accuracy_score(yte, test_predictions)
    report = classification_report(yte, test_predictions, output_dict=True, zero_division=0)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(vectorizer, VECTORIZER_PATH)

    info = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "train_samples": len(Xtr),
        "test_samples": len(Xte),
        "classes": sorted(list(model.classes_)),
        "test_accuracy": round(accuracy, 4),
        "per_class_f1": {
            cls: round(report[cls]["f1-score"], 4)
            for cls in report if cls in model.classes_
        },
    }
    TRAINING_INFO_PATH.write_text(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))

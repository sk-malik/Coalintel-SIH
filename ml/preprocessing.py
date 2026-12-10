"""
Loads the training dataset and produces a stratified train/test split.

Shared path constants live here since ml/train.py, ml/classify.py, and
backend/routers.py (for /api/training/status) all need to agree on where
the dataset and saved model artifacts live.
"""

import os
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = PROJECT_ROOT / "dataset" / "mining_documents.csv"

MODEL_DIR = PROJECT_ROOT / "ml" / "saved_model"
MODEL_PATH = MODEL_DIR / "classifier.joblib"
VECTORIZER_PATH = MODEL_DIR / "vectorizer.joblib"
TRAINING_INFO_PATH = MODEL_DIR / "training_info.json"

TEST_SIZE = 0.25
RANDOM_STATE = 42


def prepare():
    """Load the dataset and return a stratified (Xtrain, Xtest, ytrain, ytest) split.

    Requires dataset/mining_documents.csv to exist -- run
    `python -m dataset.generate_dataset` first if it's missing.
    """
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATASET_PATH}. "
            "Run `python -m dataset.generate_dataset` first to generate it."
        )

    df = pd.read_csv(DATASET_PATH).dropna(subset=["text", "category"])

    if df["category"].nunique() < 2:
        raise ValueError("Need at least 2 categories in the dataset to train a classifier.")

    value_counts = df["category"].value_counts()
    too_few = value_counts[value_counts < 2]
    if not too_few.empty:
        raise ValueError(
            "The least populated classes have only 1 member, which is too few for a "
            f"stratified split. Classes with too few members: {list(too_few.index)}"
        )

    Xtr, Xte, ytr, yte = train_test_split(
        df.text.astype(str),
        df.category.astype(str),
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=df.category,
    )
    return Xtr, Xte, ytr, yte

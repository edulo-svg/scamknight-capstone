"""Shared helpers for the evaluation scripts."""

import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, confusion_matrix,
)

from engine import config


def load_local() -> pd.DataFrame:
    """The Malaysian local sample (the engine's real target distribution)."""
    df = pd.read_csv(config.LOCAL_SAMPLES_DIR / "local_sample.csv")
    df["label"] = df["label"].astype(str).str.lower().map(config.LABEL_MAP).astype(int)
    df["text"] = df["text"].astype(str)
    return df[["label", "text"]]


def load_uci_test(sample: int | None = None, seed: int = 42) -> pd.DataFrame:
    """UCI held-out test split. Optionally a stratified subsample for speed."""
    df = pd.read_csv(config.PROCESSED_DIR / "test.csv")
    df["text"] = df["text"].astype(str)
    if sample is not None and sample < len(df):
        df = (df.groupby("label", group_keys=False)
                .apply(lambda g: g.sample(n=max(1, round(sample * len(g) / len(df))),
                                          random_state=seed))
                .reset_index(drop=True))
    return df[["label", "text"]]


def metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_true, y_pred, zero_division=0), 4),
        "f1": round(f1_score(y_true, y_pred, zero_division=0), 4),
        "confusion": confusion_matrix(y_true, y_pred).tolist(),
    }

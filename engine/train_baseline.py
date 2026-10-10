"""
Step 3 - Baseline model: TF-IDF + Logistic Regression.

Methodology (CRISP-DM, baseline first):
    - Fit on TRAIN, tune the regularisation strength C on the VALIDATION set,
      then run the TEST set exactly ONCE. We never tune on test.
    - We then score the model on the Malaysian LOCAL SAMPLE and print both
      results side by side, because (per the proposal's earlier experiment) a
      high UCI score does NOT mean the system catches local scams.

Outputs:
    models/baseline.joblib                      (vectoriser + model)
    evaluation/baseline_metrics.json            (UCI-test + local-sample metrics)
    evaluation/baseline_confusion_matrix.png    (UCI-test confusion matrix)

Run from the project root:
    python -m engine.train_baseline
"""

import json

import joblib
import matplotlib
matplotlib.use("Agg")  # headless: write PNGs, never open a window
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    ConfusionMatrixDisplay,
)

from engine import config
from engine.preprocess import clean_for_model

# Candidate regularisation strengths to try on the validation set.
C_GRID = [0.1, 1.0, 10.0, 100.0]


def _load(split: str) -> pd.DataFrame:
    df = pd.read_csv(config.PROCESSED_DIR / f"{split}.csv")
    df["clean"] = df["text"].map(clean_for_model)
    return df


def _build(C: float) -> Pipeline:
    return Pipeline([
        # 1-2 grams capture short scam phrases; min_df=2 drops one-off typos;
        # class_weight balances the spam-minority classes.
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(C=C, max_iter=1000, class_weight="balanced")),
    ])


def _metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
        "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
        "recall": round(recall_score(y_true, y_pred, zero_division=0), 4),
        "f1": round(f1_score(y_true, y_pred, zero_division=0), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def main() -> None:
    train, val, test = _load("train"), _load("val"), _load("test")

    # --- Tune C on the validation set (pick best F1) ---
    print("=== Step 3: Baseline (TF-IDF + LogReg) ===")
    print("Tuning C on validation set:")
    best_C, best_f1, best_pipe = None, -1.0, None
    for C in C_GRID:
        pipe = _build(C)
        pipe.fit(train["clean"], train["label"])
        f1 = f1_score(val["label"], pipe.predict(val["clean"]), zero_division=0)
        print(f"  C={C:<6} -> val F1 {f1:.4f}")
        if f1 > best_f1:
            best_C, best_f1, best_pipe = C, f1, pipe
    print(f"Best C = {best_C} (val F1 {best_f1:.4f})")

    # --- ONE test run with the chosen model ---
    test_metrics = _metrics(test["label"], best_pipe.predict(test["clean"]))

    # --- Local-sample evaluation (the honest check) ---
    local = pd.read_csv(config.LOCAL_SAMPLES_DIR / "local_sample.csv")
    local["clean"] = local["text"].map(clean_for_model)
    local["label"] = local["label"].astype(str).str.lower().map(config.LABEL_MAP)
    local_pred = best_pipe.predict(local["clean"])
    local_metrics = _metrics(local["label"], local_pred)
    local_metrics["n"] = int(len(local))

    # --- Side-by-side table ---
    print("\n            UCI-test     Local-sample")
    for m in ["accuracy", "precision", "recall", "f1"]:
        print(f"  {m:9}: {test_metrics[m]:>8.4f}     {local_metrics[m]:>8.4f}")
    print(f"\n  UCI-test confusion [ [TN FP] [FN TP] ]: {test_metrics['confusion_matrix']}")
    print(f"  Local    confusion [ [TN FP] [FN TP] ]: {local_metrics['confusion_matrix']}")

    # Per-message local result WITHOUT printing message text (PII rule).
    print("\n  Local-sample per-message (no text shown - PII):")
    for i, (true, pred) in enumerate(zip(local["label"], local_pred)):
        mark = "ok " if true == pred else "MISS"
        print(f"    #{i:<2} true={true} pred={pred} [{mark}]")

    # --- Save artifacts ---
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    config.EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipe, config.MODELS_DIR / "baseline.joblib")

    with open(config.EVALUATION_DIR / "baseline_metrics.json", "w") as f:
        json.dump({
            "model": "tfidf_logreg",
            "best_C": best_C,
            "uci_test": test_metrics,
            "local_sample": local_metrics,
        }, f, indent=2)

    disp = ConfusionMatrixDisplay(
        confusion_matrix(test["label"], best_pipe.predict(test["clean"])),
        display_labels=["ham", "spam"],
    )
    disp.plot(cmap="Blues", colorbar=False)
    plt.title("Baseline (TF-IDF + LogReg) - UCI test")
    plt.tight_layout()
    plt.savefig(config.EVALUATION_DIR / "baseline_confusion_matrix.png", dpi=120)

    print(f"\nSaved: models/baseline.joblib, evaluation/baseline_metrics.json, "
          f"evaluation/baseline_confusion_matrix.png")


if __name__ == "__main__":
    main()

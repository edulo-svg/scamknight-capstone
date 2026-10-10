"""
Step 11 - Baseline vs DistilBERT comparison.

Compares the two models directly on UCI-test and the local sample. The baseline
metrics come from training (evaluation/baseline_metrics.json). DistilBERT
metrics are computed here IF the fine-tuned model is present in models/distilbert/
(otherwise we say so). Both are evaluated as pure classifiers at P(spam) >= 0.5,
so the comparison is apples-to-apples.

Run:  python -m evaluation.compare_models
"""

import json

from engine import config
from engine import model_provider
from evaluation._common import load_local, load_uci_test, metrics


def _model_metrics_on(df) -> dict:
    """Classify each row with the ACTIVE model at P(spam) >= 0.5."""
    preds = [1 if (model_provider.scam_probability(t) or 0) >= 0.5 else 0
             for t in df["text"]]
    return metrics(df["label"], preds)


def main():
    # Baseline from the saved training run.
    bpath = config.EVALUATION_DIR / "baseline_metrics.json"
    print("=== Baseline (TF-IDF + LogReg) ===")
    if bpath.exists():
        b = json.loads(bpath.read_text())
        for split in ("uci_test", "local_sample"):
            m = b[split]
            print(f"  {split:12} acc {m['accuracy']:.3f}  prec {m['precision']:.3f}  "
                  f"rec {m['recall']:.3f}  f1 {m['f1']:.3f}")
    else:
        print("  baseline_metrics.json not found -- run engine.train_baseline first.")

    # DistilBERT, only if present (active model must be distilbert).
    print("\n=== DistilBERT (fine-tuned) ===")
    if model_provider.active_model() == "distilbert":
        uci = load_uci_test()
        local = load_local()
        mu, ml = _model_metrics_on(uci), _model_metrics_on(local)
        print(f"  uci_test     acc {mu['accuracy']:.3f}  prec {mu['precision']:.3f}  "
              f"rec {mu['recall']:.3f}  f1 {mu['f1']:.3f}")
        print(f"  local_sample acc {ml['accuracy']:.3f}  prec {ml['precision']:.3f}  "
              f"rec {ml['recall']:.3f}  f1 {ml['f1']:.3f}")
    else:
        print("  Not trained yet. Run notebooks/distilbert_finetune.ipynb on Colab,")
        print("  unzip into models/distilbert/, then re-run this script.")


if __name__ == "__main__":
    main()

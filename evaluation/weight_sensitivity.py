"""
Step 11 - Weight sensitivity.

Shows how the final verdict shifts as the scoring weights change, on the local
sample. Helps EDO justify the chosen weights (and see the trade-offs) in the
report. Uses the weighted-average core (no overrides) so the weights' effect is
isolated.

Run:  python -m evaluation.weight_sensitivity
"""

import csv

import pandas as pd

from engine import config
from engine.checks import urgency, impersonation, money, link, spelling
from evaluation._common import load_local

CHECK_FNS = {"urgency": urgency.check, "impersonation": impersonation.check,
             "money_request": money.check, "suspicious_link": link.check,
             "spelling": spelling.check}

# Weight schemes to compare (each must sum to 100).
SCHEMES = {
    "proposal (22/22/22/22/12)": {"urgency": 22, "impersonation": 22,
                                  "money_request": 22, "suspicious_link": 22, "spelling": 12},
    "equal (20 each)": {k: 20 for k in CHECK_FNS},
    "money-heavy (15/20/35/20/10)": {"urgency": 15, "impersonation": 20,
                                     "money_request": 35, "suspicious_link": 20, "spelling": 10},
    "impersonation-heavy (18/34/18/20/10)": {"urgency": 18, "impersonation": 34,
                                             "money_request": 18, "suspicious_link": 20, "spelling": 10},
    "spelling-zero (25/25/25/25/0)": {"urgency": 25, "impersonation": 25,
                                      "money_request": 25, "suspicious_link": 25, "spelling": 0},
}


def main():
    df = load_local()
    comps = pd.DataFrame([{**{k: CHECK_FNS[k](t)["score"] for k in CHECK_FNS},
                           "label": lab}
                          for lab, t in zip(df["label"], df["text"])])

    print("Weight sensitivity on the LOCAL sample "
          f"(Medium threshold = {config.BAND_MEDIUM_MIN}):\n")
    print(f"  {'scheme':40} {'recall':>7} {'FP':>4} {'scams>=Med':>11}")
    rows = []
    for name, w in SCHEMES.items():
        assert sum(w.values()) == 100, f"{name} does not sum to 100"
        score = comps.apply(lambda r: sum(r[k] * w[k] for k in CHECK_FNS) / 100, axis=1)
        pred = (score >= config.BAND_MEDIUM_MIN).astype(int)
        tp = int(((pred == 1) & (comps.label == 1)).sum())
        fp = int(((pred == 1) & (comps.label == 0)).sum())
        n_spam = int((comps.label == 1).sum())
        recall = round(tp / n_spam, 3) if n_spam else 0
        print(f"  {name:40} {recall:>7.3f} {fp:>4} {tp:>6}/{n_spam}")
        rows.append({"scheme": name, "recall": recall, "false_positives": fp,
                     "scams_flagged": f"{tp}/{n_spam}"})

    config.EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.EVALUATION_DIR / "weight_sensitivity.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scheme", "recall", "false_positives", "scams_flagged"])
        w.writeheader(); w.writerows(rows)
    print("\nSaved: evaluation/weight_sensitivity.csv")


if __name__ == "__main__":
    main()

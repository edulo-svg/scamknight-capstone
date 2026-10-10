"""
Step 11 - Full-engine evaluation for the report (Chapter 4).

Produces, on both the LOCAL Malaysian sample and a UCI-test subsample:
  1. Full-engine metrics at the Medium (>=40) and High (>=70) thresholds.
  2. The list of every false positive and false negative (Medium threshold).
  3. Per-check firing rate on scam vs genuine (how often each check fires).
  4. Ablation: engine F1 with each single check removed (what each contributes).

Writes CSVs to evaluation/ and prints tables. Uses whichever model is active
(baseline now, DistilBERT once trained -- see model_provider).

Run:  python -m evaluation.evaluate
"""

import csv

import pandas as pd

from engine import config
from engine.aggregator import assess_message
from engine.checks import urgency, impersonation, money, link, spelling
from engine.model_provider import active_model
from evaluation._common import load_local, load_uci_test, metrics

CHECK_FNS = {
    "urgency": urgency.check,
    "impersonation": impersonation.check,
    "money_request": money.check,
    "suspicious_link": link.check,
    "spelling": spelling.check,
}
UCI_SUBSAMPLE = 300  # keep runtime reasonable; engine runs spaCy per message


def _evaluate_set(name: str, df: pd.DataFrame) -> dict:
    """Run the engine on a labelled set; return everything we report."""
    rows = []
    for _, r in df.iterrows():
        res = assess_message(r["text"])
        comps = {k: CHECK_FNS[k](r["text"])["score"] for k in CHECK_FNS}
        rows.append({"label": int(r["label"]), "text": r["text"],
                     "score": res["risk_score"], **comps})
    data = pd.DataFrame(rows)

    # Metrics at both thresholds (predict scam if score >= threshold).
    out = {"n": len(data), "spam": int(data["label"].sum())}
    for band, thr in [("medium", config.BAND_MEDIUM_MIN), ("high", config.BAND_HIGH_MIN)]:
        pred = (data["score"] >= thr).astype(int)
        out[band] = metrics(data["label"], pred)

    # FP / FN at the Medium threshold.
    pred_med = (data["score"] >= config.BAND_MEDIUM_MIN).astype(int)
    out["fp"] = data[(pred_med == 1) & (data["label"] == 0)]
    out["fn"] = data[(pred_med == 0) & (data["label"] == 1)]

    # Per-check firing rate (component score > 0), scam vs genuine.
    firing = {}
    for k in CHECK_FNS:
        scam = (data.loc[data.label == 1, k] > 0).mean() if out["spam"] else 0
        gen = (data.loc[data.label == 0, k] > 0).mean() if (len(data) - out["spam"]) else 0
        firing[k] = (round(scam, 3), round(gen, 3))
    out["firing"] = firing

    # Ablation: drop each check's contribution, recompute weighted-average core
    # (no overrides, so this isolates the weighted model), F1 at Medium.
    def core_score(row, drop=None):
        return sum(row[k] * config.WEIGHTS[k] for k in CHECK_FNS if k != drop) / 100
    full_pred = (data.apply(lambda r: core_score(r), axis=1) >= config.BAND_MEDIUM_MIN).astype(int)
    full_f1 = metrics(data["label"], full_pred)["f1"]
    ablation = {"full_core": full_f1}
    for k in CHECK_FNS:
        pred = (data.apply(lambda r: core_score(r, drop=k), axis=1) >= config.BAND_MEDIUM_MIN).astype(int)
        ablation[f"minus_{k}"] = metrics(data["label"], pred)["f1"]
    out["ablation"] = ablation
    out["_data"] = data
    return out


def _print_and_collect(name, res, writer_rows):
    print(f"\n########## {name}  (n={res['n']}, spam={res['spam']}) ##########")
    for band in ("medium", "high"):
        m = res[band]
        print(f"  [{band:6} threshold] acc {m['accuracy']:.3f}  prec {m['precision']:.3f}  "
              f"rec {m['recall']:.3f}  f1 {m['f1']:.3f}  confusion {m['confusion']}")
        writer_rows.append({"set": name, "threshold": band, **{k: m[k] for k in
                            ("accuracy", "precision", "recall", "f1")},
                            "confusion": m["confusion"]})

    print("  Per-check firing rate (scam / genuine):")
    for k, (s, g) in res["firing"].items():
        print(f"    {k:16} scam {s:.2f}   genuine {g:.2f}")

    print("  Ablation (F1 at Medium, weighted-average core):")
    print(f"    full                {res['ablation']['full_core']:.3f}")
    for k in CHECK_FNS:
        d = res["ablation"][f"minus_{k}"] - res["ablation"]["full_core"]
        print(f"    minus {k:16} {res['ablation'][f'minus_{k}']:.3f}  (delta {d:+.3f})")

    print(f"  False positives: {len(res['fp'])} | False negatives: {len(res['fn'])}")


def main():
    print(f"Active model: {active_model()}")
    sets = {
        "LOCAL (Malaysian)": load_local(),
        f"UCI-test (subsample {UCI_SUBSAMPLE})": load_uci_test(sample=UCI_SUBSAMPLE),
    }

    config.EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    metric_rows, firing_rows, ablation_rows, fpfn_rows = [], [], [], []

    for name, df in sets.items():
        res = _evaluate_set(name, df)
        _print_and_collect(name, res, metric_rows)
        for k, (s, g) in res["firing"].items():
            firing_rows.append({"set": name, "check": k, "fire_scam": s, "fire_genuine": g})
        for k, v in res["ablation"].items():
            ablation_rows.append({"set": name, "config": k, "f1_medium": round(v, 4)})
        for kind, sub in (("FP", res["fp"]), ("FN", res["fn"])):
            for _, r in sub.iterrows():
                fpfn_rows.append({"set": name, "kind": kind, "score": r["score"],
                                  "true_label": r["label"], "text": r["text"]})

    def dump(path, rows, fields):
        with open(config.EVALUATION_DIR / path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader(); w.writerows(rows)

    dump("engine_metrics.csv", metric_rows,
         ["set", "threshold", "accuracy", "precision", "recall", "f1", "confusion"])
    dump("per_check_firing.csv", firing_rows, ["set", "check", "fire_scam", "fire_genuine"])
    dump("ablation.csv", ablation_rows, ["set", "config", "f1_medium"])
    dump("false_pos_neg.csv", fpfn_rows, ["set", "kind", "score", "true_label", "text"])
    print("\nSaved: engine_metrics.csv, per_check_firing.csv, ablation.csv, "
          "false_pos_neg.csv (in evaluation/)")


if __name__ == "__main__":
    main()

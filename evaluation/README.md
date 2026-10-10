# Evaluation scripts (for the report, Chapter 4)

Run each from the project root. Outputs (CSV/PNG/JSON) are written here.

| Command | Produces |
|---|---|
| `python -m engine.train_baseline` | `baseline_metrics.json`, `baseline_confusion_matrix.png` (UCI-test + local) |
| `python -m evaluation.evaluate` | `engine_metrics.csv`, `per_check_firing.csv`, `ablation.csv`, `false_pos_neg.csv` |
| `python -m evaluation.weight_sensitivity` | `weight_sensitivity.csv` |
| `python -m evaluation.model_stats` | model size on disk + assess_message latency (console) |
| `python -m evaluation.compare_models` | baseline vs DistilBERT metrics side by side (console) |
| `python -m evaluation.summarise_feedback [file.csv]` | averages + comments from the clarity survey |

## Notes

- All engine-level scripts use whichever model is active (baseline now,
  DistilBERT once `models/distilbert/` exists — see `engine/model_provider.py`).
- `evaluate.py` runs the engine on the **local sample** (its real target) and a
  **UCI-test subsample**. The large UCI gap is expected and is a key finding:
  the model is strong on UCI but blind to local scams; the rule engine is strong
  on local scams but not tuned to UK spam. The hybrid combines both.
- `ablation.py` output and `weight_sensitivity.py` use the **weighted-average
  core without overrides**, to isolate each check's / weight's contribution.
  The full engine (with the two documented overrides) is what `evaluate.py`
  scores at the Medium/High thresholds.
- **Clarity survey:** copy `feedback_template.csv`, have 3–5 non-technical users
  fill `score_clarity`, `reason_clarity`, `would_use` (1–5) + a comment, then run
  `summarise_feedback`.

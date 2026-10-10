"""
Step 11 - User-feedback summariser (explanation-clarity check).

The proposal calls for a small clarity check with 3-5 non-technical users:
rate (1-5) how clear the SCORE is, how clear the REASONS are, and whether they
would use the tool, plus one free-text comment. Collect answers in
evaluation/feedback_template.csv (copy it and fill in), then run this to get
the averages and comments for the report.

Run:  python -m evaluation.summarise_feedback [path_to_filled_csv]
"""

import sys

import pandas as pd

from engine import config

RATING_COLS = ["score_clarity_1to5", "reason_clarity_1to5", "would_use_1to5"]


def main():
    path = (config.EVALUATION_DIR / "feedback_template.csv"
            if len(sys.argv) < 2 else sys.argv[1])
    df = pd.read_csv(path)

    filled = df.dropna(subset=RATING_COLS, how="all")
    print(f"Responses with ratings: {len(filled)} / {len(df)}")
    if filled.empty:
        print("No ratings yet. Copy feedback_template.csv, have 3-5 users fill it,")
        print("then run:  python -m evaluation.summarise_feedback <your_file.csv>")
        return

    print("\nAverage ratings (1-5):")
    for c in RATING_COLS:
        vals = pd.to_numeric(filled[c], errors="coerce").dropna()
        if len(vals):
            print(f"  {c:22} mean {vals.mean():.2f}  (n={len(vals)})")

    comments = filled["free_text"].dropna().astype(str)
    comments = [c for c in comments if c.strip()]
    if comments:
        print("\nFree-text comments:")
        for c in comments:
            print(f"  - {c}")


if __name__ == "__main__":
    main()

"""
Step 2 - Data preparation.

Loads the UCI SMS Spam Collection, removes EXACT duplicate messages (UCI has
~400; leaving them in would leak identical texts across train/test and inflate
scores), then makes a reproducible stratified 70/15/15 train/val/test split and
saves the three CSVs to data/processed/.

Run from the project root:
    python -m engine.prepare_data
"""

import sys

import pandas as pd
import requests
from sklearn.model_selection import train_test_split

from engine import config


def download_uci_if_missing() -> None:
    """Fetch the UCI mirror into data/raw/spam.csv once."""
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    dest = config.RAW_DIR / "spam.csv"
    if dest.exists():
        return
    print(f"Downloading UCI dataset -> {dest}")
    resp = requests.get(config.UCI_MIRROR_URL, timeout=30)
    resp.raise_for_status()
    dest.write_bytes(resp.content)


def load_uci() -> pd.DataFrame:
    """Load + clean the UCI CSV into columns: label (0/1), text (str)."""
    path = config.RAW_DIR / "spam.csv"
    df = pd.read_csv(path, encoding="latin-1")

    # Keep only the first two columns (v1 = label, v2 = text); the mirror has
    # a few empty "Unnamed" trailing columns we don't want.
    df = df.iloc[:, :2]
    df.columns = ["label", "text"]

    df["label"] = df["label"].astype(str).str.strip().str.lower().map(config.LABEL_MAP)
    df["text"] = df["text"].astype(str).str.strip()
    df = df.dropna(subset=["label", "text"])
    df = df[df["text"].str.len() > 0]
    df["label"] = df["label"].astype(int)
    return df.reset_index(drop=True)


def stratified_split(df: pd.DataFrame):
    """70/15/15 stratified split with a fixed seed.

    Done in two stages: first peel off the 15% test set, then split the
    remaining 85% into train and validation. Stratifying on `label` keeps the
    spam ratio roughly equal across all three splits.
    """
    temp, test = train_test_split(
        df,
        test_size=config.TEST_RATIO,
        stratify=df["label"],
        random_state=config.RANDOM_SEED,
    )
    # val fraction relative to the remaining 85%.
    val_frac = config.VAL_RATIO / (config.TRAIN_RATIO + config.VAL_RATIO)
    train, val = train_test_split(
        temp,
        test_size=val_frac,
        stratify=temp["label"],
        random_state=config.RANDOM_SEED,
    )
    return train, val, test


def _report(name: str, df: pd.DataFrame) -> None:
    spam = df["label"].mean() * 100
    print(f"  {name:5}: {len(df):5d} rows | spam {spam:5.1f}%")


def main() -> None:
    download_uci_if_missing()

    raw_df = load_uci()
    n_raw = len(raw_df)

    deduped = raw_df.drop_duplicates(subset=["text"]).reset_index(drop=True)
    n_removed = n_raw - len(deduped)

    print("=== Step 2: Data preparation (UCI only) ===")
    print(f"Rows loaded from mirror (after dropping blanks): {n_raw}")
    print("  NOTE: proposal table says 5,574; this mirror yields the number "
          "above -> update the proposal.")
    print(f"Exact-duplicate messages removed: {n_removed}")
    print(f"Unique messages kept: {len(deduped)}")
    print(f"Overall spam ratio: {deduped['label'].mean() * 100:.1f}%")

    train, val, test = stratified_split(deduped)

    print("\nStratified 70/15/15 split (seed "
          f"{config.RANDOM_SEED}):")
    _report("train", train)
    _report("val", val)
    _report("test", test)

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, part in [("train", train), ("val", val), ("test", test)]:
        out = config.PROCESSED_DIR / f"{name}.csv"
        part.to_csv(out, index=False)
    print(f"\nSaved train/val/test CSVs -> {config.PROCESSED_DIR}")


if __name__ == "__main__":
    sys.exit(main())

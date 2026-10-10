"""
Central configuration for ScamKnight.

EVERYTHING tunable lives here, never hardcoded in logic: scoring weights, band
thresholds, data paths, the split seed, and (added in later steps) the brand
list, Manglish whitelist, and pressure phrases. EDO tunes these after
evaluation without touching the engine code.
"""

from pathlib import Path

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
LOCAL_SAMPLES_DIR = DATA_DIR / "local_samples"
MODELS_DIR = ROOT / "models"
EVALUATION_DIR = ROOT / "evaluation"

# --- Data ------------------------------------------------------------------
RANDOM_SEED = 42  # fixed seed so splits are reproducible

# Stratified split ratios (train / validation / test). Must sum to 1.0.
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

# UCI SMS Spam Collection (Kaggle mirror): columns v1 (label), v2 (text),
# latin-1 encoded. NOTE: this mirror has 5,572 rows; the proposal table says
# 5,574 -- report the real number so the proposal can be corrected.
UCI_MIRROR_URL = (
    "https://raw.githubusercontent.com/mohitgupta-1O1/"
    "Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv"
)

# String labels -> integer classes used everywhere downstream.
LABEL_MAP = {"ham": 0, "spam": 1}

# --- Scoring engine (LOCKED in the proposal) -------------------------------
# Weights MUST sum to exactly 100. Spelling is deliberately lighter: weak
# evidence on its own and a fairness risk for informal/Manglish writing.
WEIGHTS = {
    "urgency": 22,
    "impersonation": 22,
    "money_request": 22,
    "suspicious_link": 22,
    "spelling": 12,
}

# Risk bands: 0-39 Low, 40-69 Medium, 70-100 High. The Medium band is
# deliberately cautious (catch more, at the cost of some false positives).
BAND_MEDIUM_MIN = 40  # score >= this -> at least Medium
BAND_HIGH_MIN = 70    # score >= this -> High

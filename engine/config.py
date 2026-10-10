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

# Max characters accepted by the API (longer inputs are rejected, not truncated).
API_MAX_INPUT_CHARS = 20000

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

# ===========================================================================
# Check configuration (tunable word/phrase lists). All lowercase; matching is
# case-insensitive. EDO edits these after evaluation, never the check code.
# ===========================================================================

# --- Urgency: time-pressure cues (English + Bahasa Malaysia / Manglish) ---
URGENCY_PHRASES = [
    "act now", "right now", "within 24 hours", "within 24 hrs", "in 24 hours",
    "immediately", "as soon as possible", "asap", "urgent", "urgently",
    "account will be closed", "account will be suspended", "will be closed",
    "will be suspended", "account has been suspended", "account is block",
    "suspended", "last warning", "final notice", "last chance", "expires",
    "expire", "verify now", "confirm now", "update now", "do it now",
    "limited time", "hurry", "don't delay", "do not delay", "failure to",
    # Threat / fear pressure (coercion is a pressure tactic -- classic "Macau
    # scam": claim a crime, threaten consequences, demand you act now).
    "money laundering", "under investigation", "arrest", "legal action",
    "court case", "your account is involved", "blacklisted", "prosecution",
    "police report", "you are linked to",
    # Malay
    "segera", "dengan segera", "dalam masa 24 jam", "sekarang juga",
    "akaun anda akan", "tamat tempoh",
]

# --- Impersonation: commonly-imitated Malaysian organisations ---
# The brand list is the PRIMARY detector; spaCy NER is only a backup because
# en_core_web_sm misses these entities (see README gotcha).
IMPERSONATION_BRANDS = [
    "maybank", "maybank2u", "cimb", "public bank", "rhb", "hong leong",
    "ambank", "bank islam", "bank rakyat", "bank negara", "bnm", "bsn",
    "bank simpanan", "uob", "ocbc", "hsbc", "standard chartered",
    "pdrm", "polis", "police", "lhdn", "jpj", "kwsp", "epf", "socso",
    "perkeso", "immigration", "imigresen", "kastam", "customs",
    "pos laju", "poslaju", "pos malaysia", "j&t", "dhl", "gdex", "ninja van",
    "touch 'n go", "touch n go", "tng", "setel", "boost", "bigpay",
    "shopee", "lazada", "tnb", "tenaga nasional", "telekom", "unifi", "tm",
    "maxis", "celcom", "digi", "celcomdigi", "u mobile", "grab",
]

# Action cues: impersonation scores HIGHER when it claims a brand AND tells you
# to do something. (Also reused to judge "claims authority AND asks for action".)
ACTION_CUES = [
    "verify", "confirm", "update", "click", "call", "login", "log in",
    "sign in", "provide", "give your", "submit", "claim", "pay", "transfer",
    "contact", "reply", "download", "install", "unlock",
]

# --- Money / OTP request (regex + keyword rules; no model) ---
MONEY_OTP_TERMS = [
    "otp", "tac", "pin", "one time password", "one-time password",
    "verification code", "kod pengesahan", "security code",
]
MONEY_TRANSFER_TERMS = [
    "transfer", "pindahkan", "pindah wang", "bank in", "banking details",
    "bank details", "account number", "account no", "card number",
    "credit card", "debit card", "cvv", "ic number", "i/c", "online banking",
]
MONEY_PAYMENT_TERMS = [
    "pay rm", "bayar", "bayaran", "deposit", "top up", "reload",
    "release fee", "redelivery fee", "re-delivery fee", "processing fee",
    "clearance fee", "shipping fee", "claim your", "claim now", "claim prize",
    "tax refund", "refund", "won a", "you won", "free iphone", "prize",
]
MONEY_SECRECY_TERMS = [
    "do not tell anyone", "don't tell anyone", "dont tell anyone",
    "do not share this", "jangan beritahu", "keep this confidential",
    "keep it secret",
]
# For the credential-share override: a message is flagged when it ASKS you to
# hand over an OTP/TAC/PIN (solicit verb + OTP term) and is NOT a legitimate
# "never share your OTP" warning (negation guard). This precision is what keeps
# genuine bank security reminders from being falsely flagged.
MONEY_SOLICIT_VERBS = [
    "give your", "give us", "share your", "provide your", "send your",
    "send us", "key in", "enter your", "confirm your", "verify your",
    "masukkan", "tell us", "reply with",
]
MONEY_OTP_NEGATIONS = [
    "never share", "do not share", "don't share", "dont share", "never give",
    "do not give", "jangan kongsi", "jgn kongsi", "never disclose",
]

# --- Suspicious link ---
# Link shorteners hide the true destination -> risky by default.
LINK_SHORTENERS = [
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rebrand.ly", "cutt.ly", "rb.gy", "tiny.cc", "shorturl.at", "s.id",
]
# TLDs disproportionately used by scams / cheap throwaway domains.
SUSPICIOUS_TLDS = [
    ".xyz", ".top", ".info", ".click", ".link", ".online", ".site", ".buzz",
    ".tk", ".ml", ".ga", ".cf", ".gq", ".work", ".zip", ".win", ".country",
]
# Official domains, used to spot look-alikes (a domain that NAMES a brand but
# is not its real domain, e.g. "lhdn-refund.xyz" vs "lhdn.gov.my").
OFFICIAL_DOMAINS = [
    "maybank.com.my", "maybank2u.com.my", "cimb.com.my", "cimbclicks.com.my",
    "pbebank.com", "rhbgroup.com", "hlb.com.my", "lhdn.gov.my", "hasil.gov.my",
    "jpj.gov.my", "rmp.gov.my", "pos.com.my", "shopee.com.my", "lazada.com.my",
    "tnb.com.my", "touchngo.com.my", "grab.com",
]
# Offline fallback blocklist (used when there is no Safe Browsing key or the
# API call fails). A match here is treated as CONFIRMED dangerous.
KNOWN_BAD_DOMAINS = [
    "poslaju-my.top", "lhdn-refund.xyz",
]
SAFE_BROWSING_TIMEOUT = 4  # seconds; never let the API hang the request

# --- Spelling & writing quality ---
# Manglish / informal words to NEVER count as misspellings (fairness).
MANGLISH_WHITELIST = {
    "lah", "lor", "mah", "leh", "kan", "tak", "dun", "u", "ur", "pls", "pls",
    "tq", "tqvm", "otw", "bro", "sis", "mamak", "makan", "ya", "ok", "okay",
    "nvm", "lepak", "tapi", "je", "kat", "nak", "dah", "dgn", "utk", "yg",
    "sbb", "msg", "hp", "gua", "lu", "wei", "weh", "aje", "eh", "wat", "hor",
    "liao", "sia", "bila", "mcm", "sikit", "boleh", "jom", "abang", "kakak",
    "grab", "shopee", "lazada", "maybank2u", "rm", "whatsapp",
}


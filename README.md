# 🛡️ ScamKnight

An **explainable** scam-message risk scorer. Given the text of a suspicious SMS,
chat, or email, it returns a **0–100 risk score**, a **risk band (Low / Medium /
High)**, and **plain-English reasons** — never a single opaque score.

> Capstone Project 2 (Sunway University). Text-only prototype. First step toward
> a larger vision: an on-device, OS-level guard that automatically screens
> messages and links to protect people from social engineering.

## Scope

- **In:** English + some Bahasa Malaysia / Manglish. Financially motivated
  scams, phishing, impersonation.
- **Out:** voice calls, AI-voice detection, real bank/telco integration, Gmail
  integration, mobile app, on-phone deployment.

## How it works (hybrid, explainable by design)

A message runs through **five independent checks**, each returning a score
(0–100) and a short reason:

| Check | What it looks for |
|---|---|
| Urgency | Pressure phrases ("act now", "within 24 hours", "segera") + model scam-tone score |
| Impersonation | Imitated Malaysian orgs (Maybank, PDRM, LHDN, Pos Laju…) — brand list is primary, spaCy NER is backup |
| Money / OTP | Requests for transfer, bank details, TAC/OTP/PIN, fees to release a parcel/prize (regex rules) |
| Suspicious link | URL extraction, shorteners, look-alike domains/TLDs, Google Safe Browsing (offline fallback) |
| Spelling & writing | Error rate on **raw** text, length-adjusted, with a Manglish whitelist |

A **weighted scoring engine** combines them (weights sum to 100: urgency 22,
impersonation 22, money 22, link 22, spelling 12) into the final score and band.
All tunables live in `engine/config.py`.

Two **documented overrides** handle hard evidence the weighted average alone
under-weights (both explainable, both deliberately narrow):
- a link **confirmed dangerous** (Safe Browsing or the offline blocklist) → at
  least **High**;
- a message that asks you to **share your OTP/TAC/PIN** → at least **Medium**
  (a legitimate bank never asks this). This fires only on a *request* to share,
  so genuine "never share your OTP" security reminders are **not** flagged.

**Public contract** — both the API and the demo call the same function:

```python
assess_message(text: str) -> {
    "risk_score": 87,
    "risk_level": "High",
    "reasons": ["Pressures you to act immediately", "Claims to be Maybank", ...],
    "breakdown": {"urgency": 80, "impersonation": 90, "money_request": 95,
                  "suspicious_link": 70, "spelling": 40},
}
```

## Model notes (for the report)

- **spaCy gotcha:** `en_core_web_sm` returned **zero entities** for
  "Maybank has blocked your account, contact PDRM now". So the curated **brand
  list is the primary impersonation detector** and spaCy is only a backup.
- **UCI is old UK spam.** High UCI-test scores are *not* proof the system works
  on local scams; every model is also evaluated on the Malaysian local sample.

## Repo layout

```
scamknight/
  data/{raw,processed,local_samples}/
  notebooks/            # Colab notebook for DistilBERT fine-tuning
  models/               # baseline.joblib + distilbert/ (from Colab)
  engine/
    config.py preprocess.py prepare_data.py train_baseline.py aggregator.py
    checks/{urgency,impersonation,money,link,spelling}.py
  api/main.py           # FastAPI: POST /analyze, GET /health
  app/streamlit_app.py  # Streamlit demo
  tests/                # pytest: one file per check + aggregator + api
  evaluation/           # scripts + result files for the report
```

## Setup

Requires **Python 3.11+**.

```bash
py -3.11 -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env              # then add your Safe Browsing key (optional)
```

## Usage

_(Filled in as each build step lands.)_

```bash
# Prepare data (Step 2)
python -m engine.prepare_data
# Train baseline (Step 3)
python -m engine.train_baseline
# Run API (Step 7)
uvicorn api.main:app --reload
# Run demo (Step 9)
streamlit run app/streamlit_app.py
# Tests
pytest -q
# Evaluation for the report (Step 11)
python -m evaluation.evaluate
python -m evaluation.weight_sensitivity
python -m evaluation.model_stats
python -m evaluation.compare_models
```

See `evaluation/README.md` for what each script produces.

### DistilBERT (optional, trained on Colab)

The main model is fine-tuned on a **free Google Colab GPU** (CPU training takes
~2 hours; Colab ~1-2 minutes). Notebook: `notebooks/distilbert_finetune.ipynb`.

1. Open the notebook in Colab, set Runtime → GPU.
2. Upload `data/processed/{train,val,test}.csv` and
   `data/local_samples/local_sample.csv` when prompted.
3. Run all cells. It prints metrics on validation, UCI-test, and the local
   sample, then downloads `distilbert.zip`.
4. Unzip it into `models/distilbert/` in this repo.

`engine/model_provider.py` then **auto-prefers** DistilBERT over the baseline —
the API, the demo, and the urgency check all switch with no code change. Re-run
`pytest` and the evaluation scripts to compare baseline vs DistilBERT.

## Privacy

Message contents are **not logged or stored** by default. DistilBERT training is
offline; the prototype measures model size and latency to support the on-device
goal, but does **not** deploy to a phone.

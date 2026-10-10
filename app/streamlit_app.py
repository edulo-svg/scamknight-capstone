"""
Step 9 - Streamlit demo.

Paste a message -> Analyze -> coloured risk badge (green/amber/red), score,
plain-English reasons, and a per-check breakdown bar. Includes "try an example"
buttons and a disclaimer that the result is guidance, not a verdict.

Prefers the running FastAPI endpoint; if it is not up, it calls assess_message
directly so the demo always works.

Run from the project root:
    streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

import requests
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.aggregator import assess_message  # noqa: E402

API_URL = "http://127.0.0.1:8000/analyze"

LEVEL_COLOUR = {"Low": "#2e7d32", "Medium": "#f9a825", "High": "#c62828"}
PRETTY = {
    "urgency": "Urgency",
    "impersonation": "Impersonation",
    "money_request": "Money / OTP",
    "suspicious_link": "Suspicious link",
    "spelling": "Spelling",
}

# A few synthetic examples (scam + genuine) for one-click demos.
EXAMPLES = {
    "Scam: fake Maybank": "Maybank: Your account has been suspended. Verify now at bit.ly/mbk-secure or it will be closed within 24 hours.",
    "Scam: OTP phish": "Dear Costumer, you account is block. Please give your OTP to unlock.",
    "Scam: LHDN refund": "LHDN: tax refund of RM1,284 pending. Confirm bank details here: lhdn-refund.xyz",
    "Genuine: dinner": "Bro dinner at 8 tonight? Mamak near the office.",
    "Genuine: bank alert": "Maybank2u: RM50.00 debited from your account at Jaya Grocer. Not you? Call 03-5891 4744.",
}


def get_assessment(text: str) -> dict:
    """Prefer the running API; fall back to a direct function call."""
    try:
        resp = requests.post(API_URL, json={"text": text}, timeout=5)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return assess_message(text)


st.set_page_config(page_title="ScamKnight", page_icon="🛡️")
st.title("🛡️ ScamKnight")
st.caption("Paste an SMS / chat / email message to check how scam-like it is.")

# Example buttons populate the text box via session state.
if "msg" not in st.session_state:
    st.session_state["msg"] = ""
st.write("**Try an example:**")
cols = st.columns(len(EXAMPLES))
for col, (label, example) in zip(cols, EXAMPLES.items()):
    if col.button(label):
        st.session_state["msg"] = example

text = st.text_area("Message to check", key="msg", height=150,
                    placeholder="e.g. Maybank: your account is suspended, verify now...")

if st.button("Analyze", type="primary"):
    if not text.strip():
        st.warning("Please paste a message first.")
    else:
        result = get_assessment(text)
        level = result["risk_level"]
        colour = LEVEL_COLOUR.get(level, "#555")

        st.markdown(
            f"""
            <div style="background:{colour};color:white;padding:16px;
                        border-radius:10px;text-align:center;margin-bottom:8px;">
                <div style="font-size:13px;letter-spacing:1px;">RISK LEVEL</div>
                <div style="font-size:34px;font-weight:700;">{level}</div>
                <div style="font-size:18px;">Score: {result['risk_score']} / 100</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("Why?")
        for reason in result["reasons"]:
            st.markdown(f"- {reason}")

        st.subheader("Signal breakdown")
        breakdown = {PRETTY.get(k, k): v for k, v in result["breakdown"].items()}
        st.bar_chart(breakdown, horizontal=True)

        if "latency_ms" in result:
            st.caption(f"Analysed in {result['latency_ms']} ms")

st.divider()
st.caption("⚠️ ScamKnight gives **guidance**, not a verdict. It can be wrong. "
           "When unsure, contact the company directly using a number you trust, "
           "and never share your OTP/TAC/PIN with anyone.")

"""
main.py: PhishGuard API (FastAPI).

Endpoints:
  GET  /         -> short info + the model's real test metrics
  GET  /health   -> {"status": "ok"} (for uptime checks)
  POST /predict  -> {"url": "..."}  ->  label, phishing probability, 3 reasons

Run locally (from the app/ folder):
    .venv/bin/uvicorn main:app --reload --port 7860
Then open http://127.0.0.1:7860/docs for an interactive test page.
"""

import json
import os
from pathlib import Path

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from features import FEATURE_NAMES, extract_features, get_tld, normalize_host

MODEL_DIR = Path(__file__).parent / "model"
THRESHOLD = 0.5  # phishing probability >= 0.5 -> "phishing"
DISCLAIMER = ("Research demo trained on the PhiUSIIL dataset using only the "
              "hostname. It can be wrong on real URLs. Do not rely on it for "
              "security decisions.")

# ---------- Load the model once, when the server starts ----------
bundle = joblib.load(MODEL_DIR / "phishguard_rf.joblib")
model = bundle["model"]
stats = bundle["stats"]
baseline = np.array(bundle["baseline"])            # training medians
phish_col = list(model.classes_).index(bundle["phish_class"])
assert bundle["features"] == FEATURE_NAMES, "features.py does not match the model"
metrics = json.loads((MODEL_DIR / "metrics.json").read_text())

# ---------- App + CORS ----------
app = FastAPI(title="PhishGuard API", version="2.0")

# CORS lets the website (a different domain, e.g. GitHub Pages) call this API.
# ALLOWED_ORIGINS can be set on Hugging Face, e.g.
#   "https://your-name.github.io"   (several: separate with commas)
# Default "*" = any website may call it (fine for a public demo).
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


# ---------- Request / response shapes (FastAPI checks them for us) ----------
class PredictRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048,
                     examples=["https://login-secure-paypal.example.xyz/verify"])


class Reason(BaseModel):
    feature: str
    text: str      # human-readable explanation
    effect: float  # change in phishing probability caused by this feature


class PredictResponse(BaseModel):
    url: str
    host: str
    label: str                  # "phishing" or "legitimate"
    phishing_probability: float
    threshold: float
    reasons: list[Reason]
    disclaimer: str


# ---------- Explanations ----------
def describe(name, value, typical, host):
    """Plain-English text for one feature value."""
    tld = get_tld(host)
    texts = {
        "HostLength": f"Hostname is {value:.0f} characters long (typical: {typical:.0f})",
        "IsDomainIP": "Hostname is a raw IP address" if value else "Hostname is a name, not an IP address",
        "CharContinuationRate": f"Character pattern score is {value:.2f} (typical: {typical:.2f})",
        "TLDLegitimateProb": (f"Ending '.{tld}': {value:.0%} of training hosts with it were legitimate"
                              if tld else "Hostname has no top-level domain"),
        "HostCharProb": f"Letter/digit mix score is {value:.3f} (typical: {typical:.3f})",
        "TLDLength": f"Top-level domain has {value:.0f} characters",
        "NoOfSubDomain": f"Hostname has {value:.0f} subdomain level(s) (typical: {typical:.0f})",
        "NoOfLettersInHost": f"Hostname has {value:.0f} letters (typical: {typical:.0f})",
        "LetterRatioInHost": f"{value:.0%} of the hostname is letters (typical: {typical:.0%})",
        "NoOfDigitsInHost": f"Hostname has {value:.0f} digit(s) (typical: {typical:.0f})",
        "DigitRatioInHost": f"{value:.0%} of the hostname is digits (typical: {typical:.0%})",
        "NoOfHyphensInHost": f"Hostname has {value:.0f} hyphen(s) (typical: {typical:.0f})",
        "NoOfOtherSpecialCharsInHost": f"Hostname has {value:.0f} unusual character(s)",
        "IsPunycode": "Hostname uses punycode (xn--), common in look-alike domains" if value
                      else "Hostname does not use punycode",
    }
    return texts[name]


def top_reasons(x, prob, host, k=3):
    """Replace one feature at a time with its training median and see how the
    phishing probability changes. The biggest changes are the reasons.
    (A simple 'what-if' explanation, approximate, not an exact attribution.)"""
    variants = np.tile(x, (len(FEATURE_NAMES), 1))
    for i in range(len(FEATURE_NAMES)):
        variants[i, i] = baseline[i]
    probs = model.predict_proba(variants)[:, phish_col]
    effects = prob - probs  # > 0: this feature pushes towards phishing

    # For a phishing verdict show what pushed UP, otherwise what pushed DOWN
    order = np.argsort(-effects if prob >= THRESHOLD else effects)
    reasons = []
    for i in order[:k]:
        if abs(effects[i]) < 0.005:  # too small to call it a reason
            continue
        reasons.append(Reason(feature=FEATURE_NAMES[i],
                              text=describe(FEATURE_NAMES[i], x[i], baseline[i], host),
                              effect=round(float(effects[i]), 3)))
    return reasons


# ---------- Endpoints ----------
@app.get("/")
def info():
    return {"name": "PhishGuard API", "model": "Random Forest, hostname-only features",
            "test_metrics_phishing_class": metrics, "disclaimer": DISCLAIMER,
            "usage": "POST /predict with JSON {\"url\": \"...\"}"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    host = normalize_host(req.url)
    if not host:
        raise HTTPException(status_code=400, detail="Could not find a hostname in this URL.")

    x = np.array(extract_features(req.url, stats), dtype=float)
    prob = float(model.predict_proba(x.reshape(1, -1))[0, phish_col])

    return PredictResponse(
        url=req.url,
        host=host,
        label="phishing" if prob >= THRESHOLD else "legitimate",
        phishing_probability=round(prob, 4),
        threshold=THRESHOLD,
        reasons=top_reasons(x, prob, host),
        disclaimer=DISCLAIMER,
    )

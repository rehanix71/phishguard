"""
main.py: LureLens API (FastAPI), v3.

Endpoints:
  GET  /         -> short info + the model's real test metrics
  GET  /health   -> {"status": "ok"} (for uptime checks)
  POST /predict  -> {"url": "..."}  ->  verdict, model result, warnings

How the verdict is made (in this order):
  1. Rule-based warnings are computed on the whole URL (rules.py).
  2. The model scores the hostname (features.py). Its phishing probability
     is put in a band: < 0.30 safe, 0.30-0.70 suspicious, >= 0.70 likely phishing.
  3. If the registered domain is on the offline well-known list (Tranco
     top 10k) AND the list covers this host AND no warning blocks it, the
     verdict is "safe" from the list. Otherwise the verdict is the model band.
The warnings never change the model's probability; they are shown next to it.

Run locally (from the repo root):
    uvicorn main:app --app-dir app --reload --port 8000
Then open http://127.0.0.1:8000/docs for an interactive test page.
Live (Render, free plan): https://lurelens-api.onrender.com
"""

import json
import os
from pathlib import Path

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from features import FEATURE_NAMES, extract_features, normalize_host, parse_host
from rules import check_url, list_is_blocked, well_known_meta

MODEL_DIR = Path(__file__).parent / "model"
VERSION = "3.0"
DISCLAIMER = ("LureLens is a research project. The model was trained on the PhiUSIIL "
              "dataset and looks only at the hostname; it can be wrong on real URLs. "
              "Do not rely on it alone for security decisions.")

# ---------- Load the model once, when the server starts ----------
bundle = joblib.load(MODEL_DIR / "lurelens_model.joblib")
model = bundle["model"]
stats = bundle["stats"]
baseline = np.array(bundle["baseline"])            # training medians
BANDS = bundle["bands"]                            # {"safe_below", "phishing_from"}
phish_col = list(model.classes_).index(bundle["phish_class"])
assert bundle["features"] == FEATURE_NAMES, "features.py does not match the model"
metrics = json.loads((MODEL_DIR / "metrics.json").read_text())

# ---------- App + CORS ----------
app = FastAPI(title="LureLens API", version=VERSION)

# CORS: which websites may call this API from a browser.
#  - the live site on Vercel
#  - its Vercel preview builds (checklure-<something>.vercel.app)
#  - your own computer on any port (Live Server, http.server, ...)
#  - GitHub Codespaces, where the site runs on port 5500
#  - the LureLens extension in Chrome (chrome-extension://<32 letters a-p>) and in
#    Firefox (moz-extension://<random UUID>). Every
#    installed copy gets its own id (unpacked copies too), so any valid id is
#    accepted. That is fine: the API is public, read-only and uses no cookies.
# More sites can be added on the host with ALLOWED_ORIGINS (comma separated),
# e.g. in the Render dashboard (Environment), without changing the code.
SITE_URL = "https://checklure.vercel.app"
origins = [SITE_URL] + [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
ORIGIN_REGEX = (r"^(https://checklure-[a-z0-9-]+\.vercel\.app"
                r"|http://(localhost|127\.0\.0\.1)(:\d+)?"
                r"|https://[a-z0-9-]+-5500\.app\.github\.dev"
                r"|chrome-extension://[a-p]{32}"
                r"|moz-extension://[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_origin_regex=ORIGIN_REGEX,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


# ---------- Request / response shapes (FastAPI checks them for us) ----------
class PredictRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048,
                     examples=["https://login-secure-paypal.example.xyz/verify"])


class Reason(BaseModel):
    feature: str
    text: str      # human-readable explanation
    effect: float  # change in phishing probability caused by this feature


class Contribution(BaseModel):
    feature: str
    label: str     # short name for the chart
    effect: float  # same meaning as Reason.effect
    value: float   # this URL's value for the feature (what features.py computed)
    typical: float  # the median value in the training data (used for the what-if test)


class ModelResult(BaseModel):
    phishing_probability: float  # calibrated, 0..1
    band: str                    # "safe" | "suspicious" | "likely_phishing"
    confidence: float            # how sure the model is of its side: max(p, 1 - p)
    reasons: list[Reason]        # top 3 model reasons
    contributions: list[Contribution]  # every feature, biggest effect first (explain chart)


class WellKnown(BaseModel):
    listed: bool                 # registered domain is on the list
    covered: bool                # the list covers this host (not shared hosting etc.)
    used_for_verdict: bool       # the verdict came from the list
    domain: str | None
    rank: int | None             # Tranco rank, 1 = most popular


class RuleWarning(BaseModel):
    id: str
    severity: str                # "high" | "medium" | "low"
    text: str


class PredictResponse(BaseModel):
    url: str
    host: str
    registered_domain: str | None
    verdict: str                 # "safe" | "suspicious" | "likely_phishing"
    verdict_source: str          # "model" | "well_known_list"
    summary: str
    model: ModelResult
    well_known: WellKnown
    warnings: list[RuleWarning]
    disclaimer: str


# ---------- Explanations ----------
def describe(name, value, typical, host):
    """Plain-English text for one feature value."""
    parts = parse_host(host)
    suffix = parts["suffix"]
    texts = {
        "HostLength": f"Hostname is {value:.0f} characters long (typical: {typical:.0f})",
        "IsDomainIP": "Hostname is a raw IP address" if value else "Hostname is a name, not an IP address",
        "CharContinuationRate": f"Character pattern score is {value:.2f} (typical: {typical:.2f})",
        "SuffixLegitimateProb": (f"Ending '.{suffix}': {value:.0%} of training hosts with it were legitimate"
                                 if suffix else "Hostname has no known ending (public suffix)"),
        "HostCharProb": f"Letter/digit mix score is {value:.3f} (typical: {typical:.3f})",
        "SuffixLength": f"Ending '.{suffix}' has {value:.0f} characters" if suffix
                        else "Hostname has no known ending",
        "NoOfSubDomain": f"Hostname has {value:.0f} subdomain level(s) (typical: {typical:.0f})",
        "NoOfLettersInHost": f"Hostname has {value:.0f} letters (typical: {typical:.0f})",
        "LetterRatioInHost": f"{value:.0%} of the hostname is letters (typical: {typical:.0%})",
        "NoOfDigitsInHost": f"Hostname has {value:.0f} digit(s) (typical: {typical:.0f})",
        "DigitRatioInHost": f"{value:.0%} of the hostname is digits (typical: {typical:.0%})",
        "NoOfHyphensInHost": f"Hostname has {value:.0f} hyphen(s) (typical: {typical:.0f})",
        "NoOfOtherSpecialCharsInHost": f"Hostname has {value:.0f} unusual character(s)",
        "IsPunycode": "Hostname uses punycode (xn--), common in look-alike domains" if value
                      else "Hostname does not use punycode",
        "RegisteredDomainLength": (f"Registered domain '{parts['registered']}' is {value:.0f} characters "
                                   f"long (typical: {typical:.0f})" if parts["registered"]
                                   else "Hostname has no registered domain"),
        "DomainEntropy": f"Randomness of the name is {value:.2f} bits per character (typical: {typical:.2f})",
        "SubdomainLength": f"Subdomain part is {value:.0f} characters long (typical: {typical:.0f})",
    }
    return texts[name]


# Short feature names for the explain chart on the website
FEATURE_LABELS = {
    "HostLength": "Hostname length", "IsDomainIP": "IP address", "CharContinuationRate":
    "Character pattern", "SuffixLegitimateProb": "Domain ending", "HostCharProb":
    "Letter/digit mix", "SuffixLength": "Ending length", "NoOfSubDomain": "Subdomain levels",
    "NoOfLettersInHost": "Letters", "LetterRatioInHost": "Letter share", "NoOfDigitsInHost":
    "Digits", "DigitRatioInHost": "Digit share", "NoOfHyphensInHost": "Hyphens",
    "NoOfOtherSpecialCharsInHost": "Unusual characters", "IsPunycode": "Punycode",
    "RegisteredDomainLength": "Domain length", "DomainEntropy": "Name randomness",
    "SubdomainLength": "Subdomain length",
}
assert set(FEATURE_LABELS) == set(FEATURE_NAMES)


def what_if_effects(x, prob):
    """Replace one feature at a time with its training median and see how the
    phishing probability changes. effect > 0: the feature pushes towards
    phishing. (A simple 'what-if' explanation, approximate, not an exact
    attribution.)"""
    variants = np.tile(x, (len(FEATURE_NAMES), 1))
    for i in range(len(FEATURE_NAMES)):
        variants[i, i] = baseline[i]
    return prob - model.predict_proba(variants)[:, phish_col]


def contributions(x, effects):
    order = np.argsort(-np.abs(effects))
    return [Contribution(feature=FEATURE_NAMES[i], label=FEATURE_LABELS[FEATURE_NAMES[i]],
                         effect=round(float(effects[i]), 3), value=round(float(x[i]), 4),
                         typical=round(float(baseline[i]), 4)) for i in order]


def top_reasons(x, prob, host, effects, k=3):
    """The k biggest what-if effects, with a plain-English text."""
    # Leaning phishing: show what pushed UP. Leaning safe: what pushed DOWN.
    order = np.argsort(-effects if prob >= 0.5 else effects)
    reasons = []
    for i in order[:k]:
        if abs(effects[i]) < 0.005:  # too small to call it a reason
            continue
        reasons.append(Reason(feature=FEATURE_NAMES[i],
                              text=describe(FEATURE_NAMES[i], x[i], baseline[i], host),
                              effect=round(float(effects[i]), 3)))
    return reasons


def band_of(p):
    if p < BANDS["safe_below"]:
        return "safe"
    return "likely_phishing" if p >= BANDS["phishing_from"] else "suspicious"


def make_summary(verdict, source, well_known, warnings):
    if source == "well_known_list":
        return (f"{well_known['domain']} is a well-known domain (Tranco rank "
                f"{well_known['rank']:,}). The model's own score is shown separately.")
    text = {"safe": "The model sees nothing typical of phishing in this hostname.",
            "suspicious": "The model is unsure about this hostname. Check it carefully.",
            "likely_phishing": "The model finds this hostname typical of phishing."}[verdict]
    if well_known["listed"] and not well_known["covered"]:
        text += f" The well-known list does not cover this part of {well_known['domain']}."
    elif well_known["covered"]:
        text += " The well-known list was not used because of the warnings below."
    if any(w["severity"] == "high" for w in warnings):
        text += " There are serious warnings."
    return text


# ---------- Endpoints ----------
@app.get("/")
def info():
    return {"name": "LureLens API", "version": VERSION,
            "model": f"{bundle['model_name']}, hostname-only features "
                     f"(calibration: {bundle['calibration']})",
            "test_metrics_phishing_class": metrics,
            "well_known_list": well_known_meta(),
            "disclaimer": DISCLAIMER,
            "usage": "POST /predict with JSON {\"url\": \"...\"}"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    host = normalize_host(req.url)
    if not host:
        raise HTTPException(status_code=400, detail="Could not find a hostname in this URL.")

    # 1) rules (whole URL) and the well-known check
    well_known, warnings = check_url(req.url)

    # 2) model (hostname only)
    x = np.array(extract_features(req.url, stats), dtype=float)
    prob = float(model.predict_proba(x.reshape(1, -1))[0, phish_col])
    band = band_of(prob)
    effects = what_if_effects(x, prob)

    # 3) verdict
    use_list = well_known["covered"] and not list_is_blocked(warnings)
    verdict, source = ("safe", "well_known_list") if use_list else (band, "model")

    return PredictResponse(
        url=req.url,
        host=host,
        registered_domain=parse_host(host)["registered"] or None,
        verdict=verdict,
        verdict_source=source,
        summary=make_summary(verdict, source, well_known, warnings),
        model=ModelResult(phishing_probability=round(prob, 4), band=band,
                          confidence=round(max(prob, 1 - prob), 4),
                          reasons=top_reasons(x, prob, host, effects),
                          contributions=contributions(x, effects)),
        well_known=WellKnown(**well_known, used_for_verdict=use_list),
        warnings=[RuleWarning(**w) for w in warnings],
        disclaimer=DISCLAIMER,
    )

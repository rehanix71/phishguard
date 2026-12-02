"""
train_url_model.py: train the LureLens model (v3, hostname-only).

Steps:
  1. Load the PhiUSIIL CSV and remove duplicates (same steps as the notebook)
  2. Reduce every URL to its normalized hostname (see features.py)
     - drop hosts that appear with BOTH labels (cannot be learned)
     - keep each host once
  3. Split by REGISTERED DOMAIN (new in v3): all hosts of one domain
     (a.weebly.com, b.weebly.com, ...) go to the same part, so the model is
     tested on domains it has never seen.
        train 60% | validation 10% | test 30%   (stratified, random_state 42)
  4. Suffix and character statistics from the TRAINING hosts only
  5. Train two candidate models, keep the one with the best validation
     PR-AUC whose saved file is under MAX_MODEL_MB
  6. Calibrate its probabilities on the validation part, so that "0.8"
     means roughly "8 in 10 such hosts were phishing". The method (none,
     sigmoid or isotonic) is chosen by 5-fold CV inside the validation part
  7. Evaluate ONCE on the test part: classic metrics, calibration quality
     and how many hosts in each verdict band were really phishing
  8. Save model, statistics and metrics; check a few everyday URLs

Label in the dataset: 1 = legitimate, 0 = phishing (phishing is "positive").

Run from the project folder:
    app/.venv/bin/python app/train_url_model.py
"""

import html
import io
import json
import string
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score,
                             recall_score)
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from features import FEATURE_NAMES, extract_features, normalize_host, parse_host

APP_DIR = Path(__file__).parent
DATA_PATH = APP_DIR.parent / "Dataset" / "PhiUSIIL_Phishing_URL_Dataset.csv"
MODEL_DIR = APP_DIR / "model"
MODEL_FILE = "lurelens_model.joblib"
SEED = 42
SMOOTHING = 10      # suffix probability: rare suffixes are pulled towards the average
MAX_MODEL_MB = 25
BANDS = {"safe_below": 0.30, "phishing_from": 0.70}  # verdict bands


def compute_stats(hosts, labels):
    """Statistics needed by two features, from training data only."""
    # 1) SuffixLegitimateProb: smoothed share of legitimate hosts per suffix
    frame = pd.DataFrame({"suffix": [parse_host(h)["suffix"] for h in hosts],
                          "legit": (labels == 1).astype(int)})
    prior = frame["legit"].mean()
    grouped = frame.groupby("suffix")["legit"].agg(["sum", "count"])
    suffix_prob = (grouped["sum"] + SMOOTHING * prior) / (grouped["count"] + SMOOTHING)

    # 2) HostCharProb: frequency of each letter/digit in legitimate hosts
    counter = Counter()
    for h in hosts[labels == 1]:
        counter.update(c for c in h if c.isalnum())
    total = sum(counter.values())
    allowed = set(string.ascii_lowercase + string.digits)
    char_prob = {c: n / total for c, n in counter.items() if c in allowed}

    return {
        "suffix_legit_prob": {k: round(float(v), 6) for k, v in suffix_prob.items()},
        "suffix_default": round(float(prior), 6),
        "char_prob": {k: round(v, 6) for k, v in sorted(char_prob.items())},
    }


def to_matrix(urls, stats):
    """Run extract_features on every URL -> numpy array."""
    return np.array([extract_features(u, stats) for u in urls], dtype=float)


def size_mb(obj):
    """Size of the object when saved the same way as the final model."""
    buffer = io.BytesIO()
    joblib.dump(obj, buffer, compress=3)
    return buffer.tell() / 1e6


def ece(y_phish, prob, bins=10):
    """Expected calibration error: average gap between predicted probability
    and the real phishing rate, over 10 equal-width probability bins."""
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(prob, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        mask = idx == b
        if mask.any():
            total += mask.mean() * abs(prob[mask].mean() - y_phish[mask].mean())
    return total


def band_of(p):
    if p < BANDS["safe_below"]:
        return "safe"
    return "likely_phishing" if p >= BANDS["phishing_from"] else "suspicious"


def main():
    # ---------- 1) Load and clean (same as notebook) ----------
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    print("Rows loaded:", len(df))
    df = df.drop_duplicates(subset="URL")
    numeric = df.select_dtypes(include="number").columns.drop("label")
    df = df.drop_duplicates(subset=list(numeric)).reset_index(drop=True)
    print("After notebook cleaning (duplicate URLs + identical rows):", len(df))

    # ---------- 2) Hostname level ----------
    # html.unescape: some dataset URLs contain "&amp;" instead of "&"
    df["URL"] = df["URL"].map(html.unescape)
    df["host"] = df["URL"].map(normalize_host)
    df = df[df["host"] != ""]

    labels_per_host = df.groupby("host")["label"].nunique()
    conflict = labels_per_host[labels_per_host > 1].index
    df = df[~df["host"].isin(conflict)]
    print(f"Removed {len(conflict)} hosts that have both labels")

    df = df.drop_duplicates(subset="host").reset_index(drop=True)
    # group = registered domain (an IP address is its own group)
    df["group"] = [parse_host(h)["registered"] or h for h in df["host"]]
    print("Unique hosts used:", len(df),
          f"(legitimate {int((df.label == 1).sum())}, phishing {int((df.label == 0).sum())}),",
          f"{df['group'].nunique()} registered domains")

    urls = df["URL"].to_numpy()
    hosts = df["host"].to_numpy()
    labels = df["label"].to_numpy()

    # ---------- 3) Group split: 10 folds -> 3 test, 1 validation, 6 train ----------
    fold = np.empty(len(df), dtype=int)
    splitter = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=SEED)
    for k, (_, part) in enumerate(splitter.split(urls, labels, groups=df["group"])):
        fold[part] = k
    idx_test = np.where(fold < 3)[0]
    idx_val = np.where(fold == 3)[0]
    idx_train = np.where(fold >= 4)[0]
    groups = df["group"].to_numpy()
    assert not set(groups[idx_train]) & set(groups[idx_test]), "domain in train AND test"
    y_train, y_val, y_test = labels[idx_train], labels[idx_val], labels[idx_test]
    print(f"Train {len(idx_train)} | validation {len(idx_val)} | test {len(idx_test)} hosts "
          f"(phishing share {np.mean(y_train == 0):.3f} / {np.mean(y_val == 0):.3f} / "
          f"{np.mean(y_test == 0):.3f})")

    # ---------- 4) Statistics from TRAINING data only ----------
    stats = compute_stats(hosts[idx_train], y_train)
    print(f"Suffixes seen in training: {len(stats['suffix_legit_prob'])}")

    X_train = to_matrix(urls[idx_train], stats)
    X_val = to_matrix(urls[idx_val], stats)
    X_test = to_matrix(urls[idx_test], stats)
    print("Feature matrix:", X_train.shape)

    # ---------- 5) Candidates, chosen on VALIDATION data ----------
    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=150, min_samples_leaf=5, max_features="sqrt",
            random_state=SEED, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_iter=600, learning_rate=0.08, max_leaf_nodes=63,
            early_stopping=True, validation_fraction=0.1, random_state=SEED),
    }
    results = {}
    print(f"\n{'candidate':26s}{'val PR-AUC':>12s}{'size MB':>10s}")
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        col = list(model.classes_).index(0)
        pr_auc = average_precision_score(y_val == 0, model.predict_proba(X_val)[:, col])
        results[name] = {"val_pr_auc": round(float(pr_auc), 5), "size_mb": round(size_mb(model), 2)}
        print(f"{name:26s}{pr_auc:>12.5f}{results[name]['size_mb']:>10.2f}")

    allowed = [n for n in results if results[n]["size_mb"] < MAX_MODEL_MB]
    best = max(allowed, key=lambda n: results[n]["val_pr_auc"])
    base = candidates[best]
    print(f"Chosen: {best}")

    # ---------- 6) Calibrate on validation data ----------
    # FrozenEstimator: the trained model stays as it is; only a mapping
    # "raw score -> real probability" is learned from the validation part.
    # Which mapping? Compare none / sigmoid / isotonic with 5-fold CV inside
    # the validation part (Brier score, lower is better). Test stays untouched.
    method_brier = {m: [] for m in ["none", "sigmoid", "isotonic"]}
    col_raw = list(base.classes_).index(0)
    inner = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    for fit_idx, eval_idx in inner.split(X_val, y_val):
        y_eval = (y_val[eval_idx] == 0).astype(int)
        raw_eval = base.predict_proba(X_val[eval_idx])[:, col_raw]
        method_brier["none"].append(brier_score_loss(y_eval, raw_eval))
        for m in ["sigmoid", "isotonic"]:
            cal = CalibratedClassifierCV(FrozenEstimator(base), method=m)
            cal.fit(X_val[fit_idx], y_val[fit_idx])
            p = cal.predict_proba(X_val[eval_idx])[:, list(cal.classes_).index(0)]
            method_brier[m].append(brier_score_loss(y_eval, p))
    method_brier = {m: round(float(np.mean(v)), 5) for m, v in method_brier.items()}
    calibration_method = min(method_brier, key=method_brier.get)
    print(f"Calibration (validation 5-fold Brier): {method_brier} -> {calibration_method}")
    if calibration_method == "none":
        calibrated = base  # already well calibrated; no extra mapping
    else:
        calibrated = CalibratedClassifierCV(FrozenEstimator(base), method=calibration_method)
        calibrated.fit(X_val, y_val)

    # ---------- 7) Evaluate once on the test part ----------
    col_cal = list(calibrated.classes_).index(0)
    raw = base.predict_proba(X_test)[:, col_raw]
    prob = calibrated.predict_proba(X_test)[:, col_cal]
    y_phish = (y_test == 0).astype(int)
    y_pred = np.where(prob >= 0.5, 0, 1)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])  # rows = true (0, 1)

    bands = {}
    for band in ["safe", "suspicious", "likely_phishing"]:
        mask = np.array([band_of(p) == band for p in prob])
        bands[band] = {"hosts": int(mask.sum()),
                       "share_of_test": round(float(mask.mean()), 4),
                       "really_phishing": round(float(y_phish[mask].mean()), 4) if mask.any() else None}

    metrics = {
        "model": best,
        "split": "grouped by registered domain, 60/10/30, stratified, random_state 42",
        "precision": round(precision_score(y_test, y_pred, pos_label=0), 5),
        "recall": round(recall_score(y_test, y_pred, pos_label=0), 5),
        "f1": round(f1_score(y_test, y_pred, pos_label=0), 5),
        "pr_auc": round(average_precision_score(y_phish, prob), 5),
        "phishing_missed": int(cm[0, 1]),
        "false_alarms": int(cm[1, 0]),
        "test_rows": int(len(y_test)),
        "test_phishing": int(y_phish.sum()),
        "test_legitimate": int(len(y_test) - y_phish.sum()),
        "calibration": {
            "method": calibration_method,
            "validation_cv_brier": method_brier,
            "brier_before": round(brier_score_loss(y_phish, raw), 5),
            "brier_after": round(brier_score_loss(y_phish, prob), 5),
            "ece_before": round(ece(y_phish, raw), 5),
            "ece_after": round(ece(y_phish, prob), 5),
        },
        "bands": {"thresholds": BANDS, **bands},
        "candidates_validation": results,
    }

    old = {}
    for tag, file in [("v1 full URL", "metrics_v1_full_url.json"), ("v2 hostname", "metrics_v2_hostname.json")]:
        path = MODEL_DIR / file
        old[tag] = json.loads(path.read_text()) if path.exists() else {}
    print("\n=== Test set, phishing class (label 0) ===")
    print(f"{'metric':18s}{'v1 full URL':>14s}{'v2 hostname':>14s}{'v3 (this)':>14s}")
    for k in ["precision", "recall", "f1", "pr_auc", "phishing_missed", "false_alarms", "test_rows"]:
        print(f"{k:18s}{str(old['v1 full URL'].get(k, '-')):>14s}"
              f"{str(old['v2 hostname'].get(k, '-')):>14s}{str(metrics[k]):>14s}")
    print("(test sets differ: v1 random URLs, v2 random unique hosts, v3 unseen registered domains)")

    c = metrics["calibration"]
    print(f"\nCalibration ({c['method']}) on test  Brier {c['brier_before']} -> {c['brier_after']}   "
          f"ECE {c['ece_before']} -> {c['ece_after']}   (lower is better)")
    print("\nVerdict bands on the test set:")
    for band, b in bands.items():
        print(f"  {band:16s} {b['hosts']:>6d} hosts ({b['share_of_test']:.1%})  "
              f"really phishing: {b['really_phishing']:.1%}")

    order = np.argsort(-base.feature_importances_) if hasattr(base, "feature_importances_") else []
    if len(order):
        print("\nTop 5 features (impurity importance):")
        for i in order[:5]:
            print(f"  {FEATURE_NAMES[i]:28s} {base.feature_importances_[i]:.4f}")

    # ---------- 8) Save ----------
    MODEL_DIR.mkdir(exist_ok=True)
    with open(MODEL_DIR / "url_stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f)
    # "baseline" = median of each feature in the training data.
    # main.py uses it to explain a prediction (top 3 reasons).
    baseline = np.median(X_train, axis=0).tolist()
    joblib.dump({"model": calibrated, "model_name": best, "calibration": calibration_method, "features": FEATURE_NAMES,
                 "stats": stats, "phish_class": 0, "baseline": baseline, "bands": BANDS},
                MODEL_DIR / MODEL_FILE, compress=3)
    metrics["model_file_mb"] = round((MODEL_DIR / MODEL_FILE).stat().st_size / 1e6, 2)
    metrics["versions"] = {"python": sys.version.split()[0],
                           "scikit-learn": sklearn.__version__}
    with open(MODEL_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"\nSaved: model/{MODEL_FILE} ({metrics['model_file_mb']} MB), "
          "model/url_stats.json, model/metrics.json")

    # Everyday URLs (not from the dataset): model only, no well-known list
    print("\nEveryday URLs, MODEL ONLY (calibrated phishing probability):")
    everyday = ["https://google.com", "https://github.com", "https://www.amazon.com",
                "https://chat.openai.com", "https://web.whatsapp.com", "https://hbl.com"]
    for u, p in zip(everyday, calibrated.predict_proba(to_matrix(everyday, stats))[:, col_cal]):
        print(f"  {p:.2f}  {band_of(p):16s} {u}")


if __name__ == "__main__":
    main()

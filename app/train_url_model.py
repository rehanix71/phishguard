"""
train_url_model.py: train the PhishGuard model (v2, hostname-only).

Steps:
  1. Load the PhiUSIIL CSV and remove duplicates (same steps as the notebook)
  2. Reduce every URL to its normalized hostname (see features.py).
     - drop hosts that appear with BOTH labels (58 hosts, cannot be learned)
     - keep each host once, so the same host is never in train AND test
  3. Stratified 70/30 split (random_state = 42)
  4. Compute TLD and character statistics from the TRAINING hosts only
  5. Train a Random Forest, print test metrics next to the v1 (full URL) ones
  6. Save model, feature list and statistics
  7. Check a few everyday URLs and some test-set URLs

Label in the dataset: 1 = legitimate, 0 = phishing (phishing is "positive").

Run from the project folder:
    app/.venv/bin/python app/train_url_model.py
"""

import html
import json
import string
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import train_test_split

from features import FEATURE_NAMES, extract_features, get_tld, normalize_host

APP_DIR = Path(__file__).parent
DATA_PATH = APP_DIR.parent / "Dataset" / "PhiUSIIL_Phishing_URL_Dataset.csv"
MODEL_DIR = APP_DIR / "model"
OLD_METRICS = MODEL_DIR / "metrics_v1_full_url.json"  # saved from the v1 run
SEED = 42
SMOOTHING = 10  # TLD probability: rare TLDs are pulled towards the average


def compute_stats(hosts, labels):
    """Statistics needed by two features, from training data only."""
    # 1) TLDLegitimateProb: smoothed share of legitimate hosts per TLD
    frame = pd.DataFrame({"tld": [get_tld(h) for h in hosts],
                          "legit": (labels == 1).astype(int)})
    prior = frame["legit"].mean()
    grouped = frame.groupby("tld")["legit"].agg(["sum", "count"])
    tld_prob = (grouped["sum"] + SMOOTHING * prior) / (grouped["count"] + SMOOTHING)

    # 2) HostCharProb: frequency of each letter/digit in legitimate hosts
    counter = Counter()
    for h in hosts[labels == 1]:
        counter.update(c for c in h if c.isalnum())
    total = sum(counter.values())
    allowed = set(string.ascii_lowercase + string.digits)
    char_prob = {c: n / total for c, n in counter.items() if c in allowed}

    return {
        "tld_legit_prob": {k: round(float(v), 6) for k, v in tld_prob.items()},
        "tld_default": round(float(prior), 6),
        "char_prob": {k: round(v, 6) for k, v in sorted(char_prob.items())},
    }


def to_matrix(urls, stats):
    """Run extract_features on every URL -> numpy array."""
    return np.array([extract_features(u, stats) for u in urls], dtype=float)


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

    labels_per_host = df.groupby("host")["label"].nunique()
    conflict = labels_per_host[labels_per_host > 1].index
    df = df[~df["host"].isin(conflict)]
    print(f"Removed {len(conflict)} hosts that have both labels")

    df = df.drop_duplicates(subset="host").reset_index(drop=True)
    print("Unique hosts used:", len(df),
          f"(legitimate {int((df.label == 1).sum())}, phishing {int((df.label == 0).sum())})")

    urls = df["URL"].to_numpy()
    hosts = df["host"].to_numpy()
    labels = df["label"].to_numpy()

    # ---------- 3) Stratified 70/30 split ----------
    idx_train, idx_test = train_test_split(
        np.arange(len(df)), test_size=0.30, stratify=labels, random_state=SEED)
    y_train, y_test = labels[idx_train], labels[idx_test]
    print(f"Train rows: {len(idx_train)}  Test rows: {len(idx_test)}")

    # ---------- 4) Statistics from TRAINING data only ----------
    stats = compute_stats(hosts[idx_train], y_train)
    print(f"TLDs seen in training: {len(stats['tld_legit_prob'])}")

    # Features are built from the full URL string with the same function
    # the API uses (it reduces the URL to its hostname internally)
    X_train = to_matrix(urls[idx_train], stats)
    X_test = to_matrix(urls[idx_test], stats)
    print("Feature matrix:", X_train.shape)

    # ---------- 5) Train and evaluate ----------
    model = RandomForestClassifier(n_estimators=100, max_depth=None,
                                   random_state=SEED, n_jobs=-1)
    model.fit(X_train, y_train)

    phish_col = list(model.classes_).index(0)  # column of class 0 = phishing
    phish_prob = model.predict_proba(X_test)[:, phish_col]
    y_pred = model.predict(X_test)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])  # rows = true (0, 1)

    metrics = {
        "precision": round(precision_score(y_test, y_pred, pos_label=0), 5),
        "recall": round(recall_score(y_test, y_pred, pos_label=0), 5),
        "f1": round(f1_score(y_test, y_pred, pos_label=0), 5),
        "pr_auc": round(average_precision_score((y_test == 0).astype(int), phish_prob), 5),
        "phishing_missed": int(cm[0, 1]),
        "false_alarms": int(cm[1, 0]),
        "test_rows": int(len(y_test)),
        "test_phishing": int((y_test == 0).sum()),
        "test_legitimate": int((y_test == 1).sum()),
    }

    # Side-by-side table: v1 (full URL, 21 features) vs v2 (hostname only)
    old = json.loads(OLD_METRICS.read_text()) if OLD_METRICS.exists() else {}
    print("\n=== Test set, phishing class (label 0) ===")
    print(f"{'metric':18s}{'v1 full URL':>14s}{'v2 hostname':>14s}")
    for k in ["precision", "recall", "f1", "pr_auc", "phishing_missed",
              "false_alarms", "test_rows"]:
        print(f"{k:18s}{str(old.get(k, '-')):>14s}{str(metrics[k]):>14s}")
    print("(v1 test set = 70,369 URLs; v2 test set = unique hosts, so the sets differ)")

    importances = sorted(zip(FEATURE_NAMES, model.feature_importances_),
                         key=lambda t: t[1], reverse=True)
    print("\nTop 5 features (impurity importance):")
    for name, value in importances[:5]:
        print(f"  {name:28s} {value:.4f}")

    # ---------- 6) Save ----------
    MODEL_DIR.mkdir(exist_ok=True)
    with open(MODEL_DIR / "url_stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f)
    # "baseline" = median of each feature in the training data.
    # main.py uses it to explain a prediction (top 3 reasons).
    baseline = np.median(X_train, axis=0).tolist()
    joblib.dump({"model": model, "features": FEATURE_NAMES, "stats": stats,
                 "phish_class": 0, "baseline": baseline},
                MODEL_DIR / "phishguard_rf.joblib", compress=3)
    metrics["versions"] = {"python": sys.version.split()[0],
                           "scikit-learn": sklearn.__version__}
    with open(MODEL_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print("\nSaved: model/phishguard_rf.joblib, model/url_stats.json, model/metrics.json")

    # ---------- 7) Checks on real URLs ----------
    def show(title, url_list, true_labels=None):
        print("\n" + title)
        probs = model.predict_proba(to_matrix(url_list, stats))[:, phish_col]
        for i, (u, p) in enumerate(zip(url_list, probs)):
            verdict = "PHISHING" if p >= 0.5 else "legit"
            truth = ""
            if true_labels is not None:
                truth = "  (true: " + ("phishing" if true_labels[i] == 0 else "legit") + ")"
            print(f"  {p:.2f}  {verdict:8s} {u[:75]}{truth}")

    # Everyday URLs (not from the dataset). "Correct" answer = legit
    show("Everyday URLs (phishing probability):", [
        "https://google.com", "https://www.google.com", "https://github.com",
        "https://github.com/explore", "https://en.wikipedia.org/wiki/Phishing",
        "https://www.amazon.com"])

    # Random URLs from the TEST set (the model never saw these hosts)
    rng = np.random.default_rng(SEED)
    test_phish = idx_test[y_test == 0]
    test_legit = idx_test[y_test == 1]
    pick = np.concatenate([rng.choice(test_phish, 8, replace=False),
                           rng.choice(test_legit, 4, replace=False)])
    show("Random test-set URLs (8 phishing, 4 legit):", urls[pick], labels[pick])


if __name__ == "__main__":
    main()

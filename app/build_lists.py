"""
build_lists.py: build the two offline lists used by rules.py.

1. model/well_known_top10k.csv
   The first 10,000 entries of a Tranco top-1M list (https://tranco-list.eu),
   kept only when the entry is itself a registered domain. Entries that are
   public suffixes (cloudfront.net, workers.dev, ...) are skipped: their
   subdomains belong to many different people.

2. model/shared_hosting.json
   Well-known domains where users get their own subdomains (site builders,
   cloud storage, form tools). They are found from data: a well-known domain
   with at least MIN_PHISH phishing subdomains in PhiUSIIL. A short manual
   list is added, and two domains are removed on purpose (see below).
   For these domains the well-known list only covers the bare domain
   (weebly.com), not subdomains (anything.weebly.com).

The list is NOT used to train or test the model.

Usage (download and unzip the Tranco list first):
    curl -L -o top-1m.csv.zip https://tranco-list.eu/top-1m.csv.zip
    curl https://tranco-list.eu/top-1m-id            # prints the list id
    unzip top-1m.csv.zip
    app/.venv/bin/python app/build_lists.py top-1m.csv <list-id>
"""

import csv
import datetime
import html
import json
import sys
from pathlib import Path

import pandas as pd

from features import normalize_host, parse_host

APP_DIR = Path(__file__).parent
DATA_PATH = APP_DIR.parent / "Dataset" / "PhiUSIIL_Phishing_URL_Dataset.csv"
MODEL_DIR = APP_DIR / "model"
TOP_N = 10_000
MIN_PHISH = 3

# Well-known platforms where anyone can create a subdomain, added by hand
MANUAL_SHARED = {
    "wixsite.com", "squarespace.com", "webflow.io", "000webhostapp.com",
    "blogspot.com", "wordpress.com", "notion.site", "ngrok.io", "ngrok-free.app",
    "glitch.me", "repl.co", "framer.website", "carrd.co", "square.site",
}
# Found by the data rule but removed on purpose:
#   binance.com: PhiUSIIL labels even www.binance.com as phishing (label
#                noise); its subdomains belong to Binance.
#   google.com:  only some subdomains carry user content (sites, docs, ...);
#                rules.py handles them in USER_CONTENT_SUBDOMAINS.
NOT_SHARED = {"binance.com", "google.com"}


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: build_lists.py <tranco top-1m.csv> <tranco list id>")
    tranco_path, list_id = sys.argv[1], sys.argv[2]

    # ---------- 1) well-known list ----------
    kept, seen = [], set()
    with open(tranco_path, encoding="utf-8") as f:
        for rank, domain in csv.reader(f):
            if int(rank) > TOP_N:
                break
            domain = domain.strip().lower()
            if parse_host(domain)["registered"] == domain and domain not in seen:
                seen.add(domain)
                kept.append((int(rank), domain))
    skipped = TOP_N - len(kept)

    out = MODEL_DIR / "well_known_top10k.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(f"# Source: Tranco top-1M list, id {list_id} (https://tranco-list.eu/list/{list_id})\n")
        f.write(f"# Downloaded: {datetime.date.today().isoformat()}; first {TOP_N} ranks, "
                f"{skipped} entries that are public suffixes skipped\n")
        csv.writer(f).writerows(kept)
    print(f"Well-known list: {len(kept)} domains ({skipped} public-suffix entries skipped) -> {out.name}")

    # ---------- 2) shared hosting ----------
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig", usecols=["URL", "label"])
    df["host"] = df["URL"].map(html.unescape).map(normalize_host)
    df = df.drop_duplicates(subset="host")
    parts = df["host"].map(parse_host)
    df["registered"] = parts.map(lambda p: p["registered"])
    df["subdomain"] = parts.map(lambda p: p["subdomain"])

    under = df[df["registered"].isin(seen) & (df["subdomain"] != "") & (df["label"] == 0)]
    counts = under.groupby("registered").size()
    from_data = set(counts[counts >= MIN_PHISH].index)

    shared = sorted((from_data | (MANUAL_SHARED & seen)) - NOT_SHARED)
    evidence = {d: int(counts.get(d, 0)) for d in shared}
    (MODEL_DIR / "shared_hosting.json").write_text(json.dumps({
        "about": ("Well-known domains where users create their own subdomains. "
                  f"Rule: >= {MIN_PHISH} phishing subdomains in PhiUSIIL, plus a manual "
                  "list, minus binance.com and google.com (see build_lists.py)."),
        "tranco_list_id": list_id,
        "domains": shared,
        "phishing_subdomains_in_phiusiil": evidence,
    }, indent=2), encoding="utf-8")
    print(f"Shared hosting: {len(shared)} domains ({len(from_data)} from data, "
          f"{len(MANUAL_SHARED & seen)} manual in top {TOP_N}) -> shared_hosting.json")


if __name__ == "__main__":
    main()

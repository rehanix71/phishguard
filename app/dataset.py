"""
dataset.py: load the PhiUSIIL Phishing URL Dataset.

Dataset: PhiUSIIL Phishing URL Dataset by A. Prasad and S. Chandra,
UCI Machine Learning Repository, id 967, licensed CC BY 4.0.
https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset

The CSV is not stored in the repository. The first call downloads it with
ucimlrepo and saves a copy in app/data/ (gitignored); later calls read
that copy.

Label: 1 = legitimate, 0 = phishing.
"""

from pathlib import Path

import pandas as pd

UCI_ID = 967
CACHE = Path(__file__).parent / "data" / "PhiUSIIL_Phishing_URL_Dataset.csv"


def load_phiusiil():
    """Return the full dataset as a DataFrame (all 56 columns)."""
    if not CACHE.exists():
        from ucimlrepo import fetch_ucirepo  # only needed for the first download
        print(f"Downloading PhiUSIIL (UCI id {UCI_ID}) with ucimlrepo ...")
        df = fetch_ucirepo(id=UCI_ID).data.original
        CACHE.parent.mkdir(exist_ok=True)
        df.to_csv(CACHE, index=False)
        print(f"Saved a local copy: {CACHE}")
    df = pd.read_csv(CACHE, encoding="utf-8-sig")
    df.columns = [c.lstrip("﻿") for c in df.columns]  # a byte-order mark can stick to the first name
    return df

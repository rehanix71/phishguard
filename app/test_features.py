"""
test_features.py: check features.py in two ways.

Part A: small unit tests (fixed inputs -> expected outputs).
Part B: compare our features with the PhiUSIIL dataset columns on every
        cleaned row and report how many values match.

Our features use the NORMALIZED hostname (no "www."), while the dataset
counts "www." as part of the domain. So before comparing we remove that
difference from the dataset value (e.g. DomainLength - 4 when the domain
starts with "www.").

Features that cannot be compared:
  - TLDLegitimateProb, HostCharProb: the dataset built these from outside
    statistics; we build them from our training data.
  - Letter/digit/hyphen/special counts: the dataset counts the WHOLE URL,
    we count only the host.

Run from the project folder:
    app/.venv/bin/python app/test_features.py
"""

import html
from pathlib import Path

import pandas as pd

from features import FEATURE_NAMES, extract_features, normalize_host

DATA_PATH = Path(__file__).parent.parent / "Dataset" / "PhiUSIIL_Phishing_URL_Dataset.csv"


# ---------- Part A: unit tests ----------

def test_feature_count_and_order():
    values = extract_features("https://www.example.com")
    assert len(values) == len(FEATURE_NAMES) == 14


def test_normalization():
    # Same host written in different ways -> same features
    a = extract_features("HTTPS://www.Example.com:8080/login?id=1")
    b = extract_features("example.com")
    assert a == b
    assert normalize_host("http://WWW.Site.co.uk/path") == "site.co.uk"


def test_ip_and_punycode():
    f = dict(zip(FEATURE_NAMES, extract_features("http://192.168.1.10/admin")))
    assert f["IsDomainIP"] == 1 and f["TLDLength"] == 0
    f = dict(zip(FEATURE_NAMES, extract_features("https://xn--pple-43d.com")))
    assert f["IsPunycode"] == 1


def test_char_continuation_example():
    # 'ethereum-uma.com' -> core 'ethereum-uma' -> (8 + 0 + 1) / 12 = 0.75
    f = dict(zip(FEATURE_NAMES, extract_features("http://ethereum-uma.com")))
    assert abs(f["CharContinuationRate"] - 0.75) < 1e-9


def run_unit_tests():
    tests = [test_feature_count_and_order, test_normalization,
             test_ip_and_punycode, test_char_continuation_example]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
            print(f"  PASS  {t.__name__}")
        except AssertionError:
            print(f"  FAIL  {t.__name__}")
    print(f"Unit tests: {passed}/{len(tests)} passed")
    return passed == len(tests)


# ---------- Part B: compare with the dataset ----------

def compare_with_dataset():
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    # Same cleaning as the notebook / training script
    df = df.drop_duplicates(subset="URL")
    numeric = df.select_dtypes(include="number").columns.drop("label")
    df = df.drop_duplicates(subset=list(numeric)).reset_index(drop=True)
    print(f"Rows compared: {len(df):,}")

    # Fake statistics are enough here: the two statistic features are not compared
    dummy_stats = {"tld_legit_prob": {}, "tld_default": 0.0, "char_prob": {}}
    ours = pd.DataFrame(
        [extract_features(html.unescape(u), dummy_stats) for u in df["URL"]],
        columns=FEATURE_NAMES)

    has_www = df["Domain"].str.lower().str.startswith("www.").astype(int)

    # (our feature, dataset value adjusted to "no www", allowed difference)
    checks = [
        ("HostLength", df["DomainLength"] - 4 * has_www, 0),
        ("IsDomainIP", df["IsDomainIP"], 0),
        ("CharContinuationRate", df["CharContinuationRate"], 0.005),
        ("TLDLength", df["TLDLength"], 0),
        ("NoOfSubDomain", df["NoOfSubDomain"] - has_www, 0),
    ]

    print(f"\n{'Feature':24s}{'Matches':>18s}{'Match %':>10s}")
    for name, expected, tol in checks:
        match = (ours[name] - expected).abs() <= tol
        print(f"{name:24s}{f'{match.sum():,} / {len(df):,}':>18s}{match.mean() * 100:>9.2f}%")
        if (~match).any():  # show up to 3 rows that do not match
            bad = df.loc[~match, "URL"].head(3)
            for i, url in bad.items():
                print(f"    e.g. ours={ours.at[i, name]:.3g} dataset={expected[i]:.3g}  {url[:70]}")

    print("\nNot compared (different definition on purpose):")
    print("  TLDLegitimateProb, HostCharProb, NoOfLettersInHost, LetterRatioInHost,")
    print("  NoOfDigitsInHost, DigitRatioInHost, NoOfHyphensInHost,")
    print("  NoOfOtherSpecialCharsInHost, IsPunycode")


if __name__ == "__main__":
    print("=== Part A: unit tests ===")
    run_unit_tests()
    print("\n=== Part B: our features vs dataset columns ===")
    compare_with_dataset()

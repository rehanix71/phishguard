"""
features.py: turn a URL into hostname-only features (PhishGuard v2).

Why hostname only?
In PhiUSIIL every legitimate URL looks like "https://www.name.tld" with no
path. A model that sees the scheme, "www." or the path learns that shortcut
and calls normal URLs such as "https://github.com" phishing (v1 did this).
So we keep only the hostname, lowercased, without "www." and without
scheme, port, path and query:

    "HTTPS://www.Example.co.uk:8080/login?id=1"  ->  "example.co.uk"

The SAME function is used for training (train_url_model.py) and for live
predictions (main.py), so training and live inputs are identical.

Two features need statistics from the TRAINING data (saved by the training
script in model/url_stats.json):
  - TLDLegitimateProb: smoothed share of legitimate hosts with this TLD
  - HostCharProb: how common the host's letters/digits are in legitimate
    training hosts
"""

import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

# Order matters: the model expects the features in exactly this order
FEATURE_NAMES = [
    "HostLength", "IsDomainIP", "CharContinuationRate", "TLDLegitimateProb",
    "HostCharProb", "TLDLength", "NoOfSubDomain", "NoOfLettersInHost",
    "LetterRatioInHost", "NoOfDigitsInHost", "DigitRatioInHost",
    "NoOfHyphensInHost", "NoOfOtherSpecialCharsInHost", "IsPunycode",
]

STATS_PATH = Path(__file__).parent / "model" / "url_stats.json"
_cached_stats = None  # loaded once, then reused


# ---------- small helpers ----------

def normalize_host(url):
    """URL -> lowercase hostname without 'www.' (empty string if none)."""
    url = url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "http://" + url  # no scheme typed: add one so parsing works
    try:
        host = urlsplit(url).hostname or ""
    except ValueError:  # badly formed URL, e.g. "http://[abc"
        return ""
    host = host.lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def is_ip(host):
    """True if the host is an IP address like 192.168.1.1."""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def get_tld(host):
    """Last part of the host, e.g. 'site.co.uk' -> 'uk'."""
    if is_ip(host) or "." not in host:
        return ""
    return host.rsplit(".", 1)[-1]


def longest_run(text, test):
    """Length of the longest run of characters where test(char) is True."""
    best = current = 0
    for ch in text:
        current = current + 1 if test(ch) else 0
        best = max(best, current)
    return best


def char_continuation_rate(host, tld):
    """(longest letter run + longest digit run + longest symbol run) / length,
    measured on the host without the TLD.
    Example: 'ethereum-uma.com' -> core 'ethereum-uma' -> (8 + 0 + 1) / 12 = 0.75"""
    core = host[: -(len(tld) + 1)] if tld else host
    if not core:
        return 0.0
    letters = longest_run(core, lambda c: c.isascii() and c.isalpha())
    digits = longest_run(core, lambda c: c.isdigit())
    symbols = longest_run(core, lambda c: not c.isalnum())
    return (letters + digits + symbols) / len(core)


def load_stats():
    """Read the training statistics saved by train_url_model.py."""
    global _cached_stats
    if _cached_stats is None:
        with open(STATS_PATH, encoding="utf-8") as f:
            _cached_stats = json.load(f)
    return _cached_stats


# ---------- main function ----------

def extract_features(url, stats=None):
    """Return a list of numbers in the order of FEATURE_NAMES."""
    if stats is None:
        stats = load_stats()

    host = normalize_host(url)
    tld = get_tld(host)
    ip = is_ip(host)
    length = max(len(host), 1)  # avoid dividing by zero for an empty host

    n_letters = sum(1 for c in host if c.isascii() and c.isalpha())
    n_digits = sum(1 for c in host if c.isdigit())
    n_hyphens = host.count("-")
    # Anything that is not a letter, digit, dot or hyphen (e.g. "_" or ":")
    n_other = sum(1 for c in host if not c.isalnum() and c not in ".-")

    # TLD probability from training data (unknown TLD -> overall average)
    tld_prob = stats["tld_legit_prob"].get(tld, stats["tld_default"])

    # Average probability of the host's letters/digits in legitimate hosts
    alnum = [c for c in host if c.isalnum()]
    char_prob = (
        sum(stats["char_prob"].get(c, 0.0) for c in alnum) / len(alnum)
        if alnum else 0.0
    )

    values = {
        "HostLength": len(host),
        "IsDomainIP": int(ip),
        "CharContinuationRate": char_continuation_rate(host, tld),
        "TLDLegitimateProb": tld_prob,
        "HostCharProb": char_prob,
        "TLDLength": len(tld),
        # dots minus one: "example.com" -> 0, "login.example.com" -> 1
        "NoOfSubDomain": 0 if ip else max(host.count(".") - 1, 0),
        "NoOfLettersInHost": n_letters,
        "LetterRatioInHost": n_letters / length,
        "NoOfDigitsInHost": n_digits,
        "DigitRatioInHost": n_digits / length,
        "NoOfHyphensInHost": n_hyphens,
        "NoOfOtherSpecialCharsInHost": n_other,
        # "xn--" = internationalised (punycode) name, used in look-alike attacks
        "IsPunycode": int("xn--" in host),
    }
    return [values[name] for name in FEATURE_NAMES]

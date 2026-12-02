"""
features.py: turn a URL into hostname features (LureLens model v3).

Why hostname only?
In PhiUSIIL every legitimate URL looks like "https://www.name.tld" with no
path. A model that sees the scheme, "www." or the path learns that shortcut
and calls normal URLs such as "https://github.com" phishing (v1 did this).
So the MODEL sees only the hostname, lowercased, without "www." and without
scheme, port, path and query:

    "HTTPS://www.Example.co.uk:8080/login?id=1"  ->  "example.co.uk"

(The path, scheme and port are still checked, but by the rule-based warnings
in rules.py, never by the model.)

v3: the hostname is split with tldextract and the Public Suffix List (PSL):

    "login.secure.example.co.uk" -> subdomain "login.secure"
                                    domain    "example"
                                    suffix    "co.uk"
                                    registered domain "example.co.uk"

The PSL snapshot that ships inside tldextract is used, so nothing is
downloaded at runtime. PSL "private" suffixes are included: on platforms
like "github.io" or "firebaseapp.com" every user gets their own site, so
"someone.github.io" is a registered domain of its own, not part of github.io.

The SAME function is used for training (train_url_model.py) and for live
predictions (main.py), so training and live inputs are identical.

Two features need statistics from the TRAINING data (saved by the training
script in model/url_stats.json):
  - SuffixLegitimateProb: smoothed share of legitimate hosts with this suffix
  - HostCharProb: how common the host's letters/digits are in legitimate
    training hosts
"""

import ipaddress
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import tldextract

# Order matters: the model expects the features in exactly this order
FEATURE_NAMES = [
    "HostLength", "IsDomainIP", "CharContinuationRate", "SuffixLegitimateProb",
    "HostCharProb", "SuffixLength", "NoOfSubDomain", "NoOfLettersInHost",
    "LetterRatioInHost", "NoOfDigitsInHost", "DigitRatioInHost",
    "NoOfHyphensInHost", "NoOfOtherSpecialCharsInHost", "IsPunycode",
    # new in v3
    "RegisteredDomainLength", "DomainEntropy", "SubdomainLength",
]

STATS_PATH = Path(__file__).parent / "model" / "url_stats.json"
_cached_stats = None  # loaded once, then reused

# suffix_list_urls=() -> never download, use the PSL snapshot bundled with
# tldextract. cache_dir=None -> do not write cache files to disk.
_EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None,
                                 include_psl_private_domains=True)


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


@lru_cache(maxsize=4096)
def parse_host(host):
    """Split a normalized host with the Public Suffix List.

    Returns a dict with subdomain, domain, suffix, registered (domain + suffix)
    is_ip and is_private (True when the suffix is a PSL "private" platform
    suffix such as github.io). For an IP address or a name without a known
    suffix (e.g. "localhost") suffix and registered are empty."""
    if is_ip(host):
        return {"subdomain": "", "domain": host, "suffix": "", "registered": "",
                "is_ip": True, "is_private": False}
    parts = _EXTRACT(host)
    registered = f"{parts.domain}.{parts.suffix}" if parts.domain and parts.suffix else ""
    return {"subdomain": parts.subdomain, "domain": parts.domain, "suffix": parts.suffix,
            "registered": registered, "is_ip": False, "is_private": bool(parts.is_private)}


def get_suffix(host):
    """Public suffix of the host, e.g. 'site.co.uk' -> 'co.uk' ('' if none)."""
    return parse_host(host)["suffix"]


def shannon_entropy(text):
    """Bits per character. 'aaaa' -> 0.0, random strings like 'x7qk2' are high."""
    if not text:
        return 0.0
    counts = Counter(text)
    n = len(text)
    return -sum(c / n * math.log2(c / n) for c in counts.values())


def longest_run(text, test):
    """Length of the longest run of characters where test(char) is True."""
    best = current = 0
    for ch in text:
        current = current + 1 if test(ch) else 0
        best = max(best, current)
    return best


def char_continuation_rate(host, suffix):
    """(longest letter run + longest digit run + longest symbol run) / length,
    measured on the host without the suffix.
    Example: 'ethereum-uma.com' -> core 'ethereum-uma' -> (8 + 0 + 1) / 12 = 0.75"""
    core = host[: -(len(suffix) + 1)] if suffix else host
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
    parts = parse_host(host)
    suffix, ip = parts["suffix"], parts["is_ip"]
    length = max(len(host), 1)  # avoid dividing by zero for an empty host

    n_letters = sum(1 for c in host if c.isascii() and c.isalpha())
    n_digits = sum(1 for c in host if c.isdigit())
    n_hyphens = host.count("-")
    # Anything that is not a letter, digit, dot or hyphen (e.g. "_" or ":")
    n_other = sum(1 for c in host if not c.isalnum() and c not in ".-")

    # Suffix probability from training data (unknown suffix -> overall average)
    suffix_prob = stats["suffix_legit_prob"].get(suffix, stats["suffix_default"])

    # Average probability of the host's letters/digits in legitimate hosts
    alnum = [c for c in host if c.isalnum()]
    char_prob = (
        sum(stats["char_prob"].get(c, 0.0) for c in alnum) / len(alnum)
        if alnum else 0.0
    )

    subdomain = parts["subdomain"]
    values = {
        "HostLength": len(host),
        "IsDomainIP": int(ip),
        "CharContinuationRate": char_continuation_rate(host, suffix),
        "SuffixLegitimateProb": suffix_prob,
        "HostCharProb": char_prob,
        "SuffixLength": len(suffix),
        # labels before the registered domain: "a.b.example.co.uk" -> 2
        "NoOfSubDomain": len(subdomain.split(".")) if subdomain else 0,
        "NoOfLettersInHost": n_letters,
        "LetterRatioInHost": n_letters / length,
        "NoOfDigitsInHost": n_digits,
        "DigitRatioInHost": n_digits / length,
        "NoOfHyphensInHost": n_hyphens,
        "NoOfOtherSpecialCharsInHost": n_other,
        # "xn--" = internationalised (punycode) name, used in look-alike attacks
        "IsPunycode": int("xn--" in host),
        "RegisteredDomainLength": len(parts["registered"]),
        # randomness of the name itself ("x7k2q9" high, "google" lower)
        "DomainEntropy": 0.0 if ip else shannon_entropy(parts["domain"]),
        "SubdomainLength": len(subdomain),
    }
    return [values[name] for name in FEATURE_NAMES]

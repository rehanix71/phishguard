"""
rules.py: checks that are NOT part of the model (LureLens v3).

Two things live here:

1. Well-known domain check
   model/well_known_top10k.csv holds the top 10,000 registered domains of a
   Tranco list (an offline copy, built by build_lists.py). If a URL's
   registered domain is on it, main.py reports "safe" from the list instead
   of the model, with two exceptions:
     - shared hosting: on platforms such as weebly.com anyone can create
       "name.weebly.com", so the platform's reputation says nothing about
       the subdomain (model/shared_hosting.json)
     - user-content subdomains of big sites, e.g. docs.google.com (Forms),
       sites.google.com (USER_CONTENT_SUBDOMAINS below)

2. Rule-based warnings
   Fixed, readable checks on the WHOLE URL (scheme, port, path, query and
   the host): IP address, punycode, brand names on the wrong domain,
   look-alike spellings, URL shorteners, redirects, and more. They are shown
   NEXT TO the model result and never change the model's probability.
   Each warning has a severity: "high", "medium" or "low".
"""

import csv
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from features import normalize_host, parse_host

MODEL_DIR = Path(__file__).parent / "model"
WELL_KNOWN_PATH = MODEL_DIR / "well_known_top10k.csv"
SHARED_HOSTING_PATH = MODEL_DIR / "shared_hosting.json"

# Subdomains of well-known sites where users publish their own content.
# A link to these can be a phishing form even though the domain is famous.
USER_CONTENT_SUBDOMAINS = {
    "google.com": {"sites", "docs", "drive", "forms", "script", "storage", "storage.cloud"},
    "office.com": {"forms", "sway"},
    "live.com": {"onedrive"},
}

# URL shorteners and link redirectors: the real destination is hidden
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "cutt.ly", "rebrand.ly", "shorturl.at", "rb.gy", "tiny.cc", "t.ly", "s.id",
    "bit.do", "lnkd.in", "1drv.ms", "qrco.de", "page.link", "app.link", "v.gd",
}

# Brands that phishing pages often imitate -> their official registered domains.
# A registered domain whose name equals the brand AND is on the well-known list
# also counts as official (e.g. amazon.de, apple.co.uk).
BRANDS = {
    "paypal": {"paypal.com", "paypal.me"},
    "apple": {"apple.com", "icloud.com"},
    "icloud": {"icloud.com", "apple.com"},
    "microsoft": {"microsoft.com", "live.com", "office.com", "microsoftonline.com", "outlook.com"},
    "office365": {"office.com", "microsoft.com", "microsoftonline.com"},
    "outlook": {"outlook.com", "live.com", "office.com", "microsoft.com"},
    "google": {"google.com", "gmail.com", "youtube.com"},
    "gmail": {"gmail.com", "google.com"},
    "amazon": {"amazon.com"},
    "netflix": {"netflix.com"},
    "facebook": {"facebook.com", "fb.com", "meta.com"},
    "instagram": {"instagram.com"},
    "whatsapp": {"whatsapp.com", "whatsapp.net"},
    "linkedin": {"linkedin.com"},
    "dropbox": {"dropbox.com"},
    "docusign": {"docusign.com", "docusign.net"},
    "adobe": {"adobe.com"},
    "chase": {"chase.com"},
    "wellsfargo": {"wellsfargo.com"},
    "bankofamerica": {"bankofamerica.com"},
    "coinbase": {"coinbase.com"},
    "binance": {"binance.com"},
    "metamask": {"metamask.io"},
    "dhl": {"dhl.com", "dhl.de"},
    "fedex": {"fedex.com"},
    "usps": {"usps.com"},
    "steam": {"steampowered.com", "steamcommunity.com"},
    "meezanbank": {"meezanbank.com"},
    "easypaisa": {"easypaisa.com.pk"},
    "jazzcash": {"jazzcash.com.pk"},
}
# Short brand names cause false hits as substrings ("steam" in "steamboat"),
# so names shorter than this must match a whole word.
MIN_SUBSTRING_BRAND = 6

SUSPICIOUS_WORDS = {
    "login", "signin", "logon", "verify", "verification", "account", "update",
    "secure", "security", "confirm", "banking", "password", "wallet", "unlock",
    "suspended", "billing", "invoice", "recover", "recovery", "authenticate",
}

RISKY_EXTENSIONS = (".exe", ".apk", ".scr", ".msi", ".bat", ".cmd", ".vbs", ".jar", ".zip", ".rar")

# Characters often swapped in look-alike domains (g00gle, paypa1)
HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t", "@": "a"})

LONG_URL = 100        # characters
MANY_SUBDOMAINS = 3   # subdomain levels


# ---------- lists (loaded once) ----------

@lru_cache(maxsize=1)
def well_known_ranks():
    """registered domain -> Tranco rank (1 = most popular)."""
    ranks = {}
    with open(WELL_KNOWN_PATH, encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        for rank, domain in csv.reader(rows):
            ranks[domain] = int(rank)
    return ranks


@lru_cache(maxsize=1)
def shared_hosting():
    return set(json.loads(SHARED_HOSTING_PATH.read_text(encoding="utf-8"))["domains"])


@lru_cache(maxsize=1)
def well_known_meta():
    """The comment lines at the top of the list file (source, list id, date)."""
    with open(WELL_KNOWN_PATH, encoding="utf-8") as f:
        return [line[1:].strip() for line in f if line.startswith("#")]


# ---------- helpers ----------

def levenshtein(a, b):
    """Number of single-character edits to turn a into b."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def words(text):
    """Split into lowercase words on anything that is not a letter or digit."""
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


def is_official(brand, registered, domain_label):
    if registered in BRANDS[brand]:
        return True
    return domain_label == brand and registered in well_known_ranks()


def warning(wid, severity, text):
    return {"id": wid, "severity": severity, "text": text}


# ---------- well-known check ----------

def check_well_known(host):
    """Is this host covered by the well-known list? Returns a dict and,
    when the list does not cover a subdomain, a warning explaining why."""
    parts = parse_host(host)
    reg, sub = parts["registered"], parts["subdomain"]
    rank = well_known_ranks().get(reg)
    result = {"listed": rank is not None, "covered": rank is not None,
              "domain": reg or None, "rank": rank}
    warnings = []
    if rank is not None and sub:
        if reg in shared_hosting():
            result["covered"] = False
            warnings.append(warning(
                "shared_hosting", "medium",
                f"Anyone can create a site on {reg}, so its good reputation does not "
                f"cover {host}."))
        elif sub in USER_CONTENT_SUBDOMAINS.get(reg, ()):
            result["covered"] = False
            warnings.append(warning(
                "user_content", "medium",
                f"{host} hosts content made by users (forms, pages, files). Phishing "
                f"pages are often published here."))
    return result, warnings


# ---------- rule-based warnings ----------

def rule_warnings(url):
    """All rule-based warnings for one URL (a list of dicts)."""
    raw = url.strip()
    scheme_given = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw))
    parsed = urlsplit(raw if scheme_given else "http://" + raw)
    host = normalize_host(raw)
    parts = parse_host(host)
    reg, sub, label = parts["registered"], parts["subdomain"], parts["domain"]
    known = reg in well_known_ranks()
    path = unquote(parsed.path or "")
    out = []

    # --- the host itself ---
    if parts["is_ip"]:
        out.append(warning("ip_address", "high",
                           "The address is a raw IP number instead of a domain name."))
    if "xn--" in host:
        try:
            shown = host.encode("ascii").decode("idna")
        except UnicodeError:
            shown = host
        out.append(warning("punycode", "high",
                           f"The domain uses punycode (shown as '{shown}'). Look-alike "
                           "domains use it to imitate real ones."))
    elif not host.isascii():
        out.append(warning("non_latin_host", "high",
                           "The domain contains non-Latin characters that can look like "
                           "normal letters."))
    if "@" in (parsed.netloc or ""):
        out.append(warning("at_symbol", "high",
                           "The URL contains '@' before the domain. Browsers ignore "
                           "everything before it, which hides the real destination."))
    try:
        port = parsed.port
    except ValueError:
        port = None
    if port not in (None, 80, 443):
        out.append(warning("unusual_port", "medium", f"The URL uses an unusual port ({port})."))
    if sub and len(sub.split(".")) >= MANY_SUBDOMAINS:
        out.append(warning("many_subdomains", "low",
                           f"The address has {len(sub.split('.'))} subdomain levels."))
    if parts["is_private"] and not known:
        out.append(warning("hosted_platform", "low",
                           f"The site is hosted on {parts['suffix']}, where anyone can "
                           "create a site."))

    # --- brand names on a domain that does not belong to the brand ---
    # A well-known domain is trusted with its own name (outlookindia.com is not
    # an Outlook fake). On shared hosting only the user's subdomain is checked.
    shared = reg in shared_hosting()
    host_text = ("" if known and not shared else sub) + "." + ("" if known else label)
    host_words = words(host_text)
    path_words = words(path) + words(parsed.query or "")
    flagged = set()
    for brand in BRANDS:
        if is_official(brand, reg, label):
            continue
        long_name = len(brand) >= MIN_SUBSTRING_BRAND
        in_host = brand in host_words or (long_name and brand in host_text)
        if in_host:
            out.append(warning("brand_in_domain", "high",
                               f"'{brand}' appears in the address, but the site is not an "
                               f"official {brand} domain."))
            flagged.add(brand)
        elif not known and (brand in path_words or (long_name and brand in path.lower())):
            out.append(warning("brand_in_path", "medium",
                               f"'{brand}' appears in the page path of a site that does not "
                               f"belong to {brand}."))
            flagged.add(brand)

    # --- look-alike spellings of brand names (g00gle, paypa1, amaz0n) ---
    if label and not known:
        for token in set(label.split("-")):
            plain = token.translate(HOMOGLYPHS)
            for brand in BRANDS:
                if brand in flagged or token == brand or len(brand) < 5:
                    continue
                # Digit swaps (appl3 -> apple) count from 5 letters; plain typos
                # only from 6, because short words collide (apply / apple).
                limit = 0 if len(brand) < MIN_SUBSTRING_BRAND else (1 if len(brand) < 9 else 2)
                if plain == brand or (limit and abs(len(plain) - len(brand)) <= limit
                                      and levenshtein(plain, brand) <= limit):
                    out.append(warning("lookalike_domain", "high",
                                       f"'{label}' looks like a misspelling of '{brand}'."))
                    flagged.add(brand)
                    break

    # --- where the link goes ---
    if reg in SHORTENERS:
        out.append(warning("shortener", "medium",
                           f"{reg} is a link shortener. The real destination is hidden; "
                           "expand the link before trusting it."))
    targets = [v for _, v in parse_qsl(parsed.query or "")
               if re.match(r"^(https?://|www\.)", v.strip(), re.I)]
    embedded = re.search(r"(?:https?:)?//(?:[a-z0-9-]+\.)+[a-z]{2,}\S*", path[1:], re.I)
    if embedded:  # e.g. /redirect/https://evil.example/login
        targets.append(embedded.group(0).split("//", 1)[1])
    # A link back to the same site is normal (login pages: facebook.com/login/?next=
    # https://www.facebook.com/). Only a different registered domain hides the real
    # destination. A target we cannot parse still counts, to stay on the safe side.
    targets = [t for t in targets if not (reg and parse_host(normalize_host(t))["registered"] == reg)]
    if targets:
        out.append(warning("redirect", "medium",
                           f"The URL forwards to another address ({targets[0][:80]}). "
                           "Check that address instead."))
    if path.lower().endswith(RISKY_EXTENSIONS):
        out.append(warning("risky_file", "medium",
                           f"The link downloads a '{path.rsplit('.', 1)[-1]}' file, a type "
                           "often used for malware."))

    # --- weaker signals ---
    if not known:
        found = sorted(SUSPICIOUS_WORDS.intersection(words(sub) + words(label) + path_words))
        if found:
            out.append(warning("suspicious_words", "medium" if len(found) >= 2 else "low",
                               "The address contains words common in phishing: "
                               + ", ".join(found[:5]) + "."))
    if scheme_given and parsed.scheme.lower() == "http":
        out.append(warning("no_https", "low", "The connection is not encrypted (http, not https)."))
    if len(raw) > LONG_URL:
        out.append(warning("long_url", "low", f"The URL is very long ({len(raw)} characters)."))
    return out


SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# The well-known list never decides the verdict when one of these fired:
# a high warning, or a link whose real destination is somewhere else.
LIST_BLOCKERS = {"shortener", "redirect"}


def list_is_blocked(warnings):
    return any(w["severity"] == "high" or w["id"] in LIST_BLOCKERS for w in warnings)


def check_url(url):
    """Well-known check + rule warnings, sorted with the most severe first."""
    host = normalize_host(url)
    well_known, list_warnings = check_well_known(host)
    warnings = list_warnings + rule_warnings(url)
    warnings.sort(key=lambda w: SEVERITY_ORDER[w["severity"]])
    return well_known, warnings

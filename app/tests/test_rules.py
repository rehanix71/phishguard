"""Tests for rules.py: the well-known list check and rule-based warnings."""

import pytest

from rules import check_url, levenshtein, list_is_blocked, shared_hosting, well_known_ranks


def ids(url):
    return {w["id"] for w in check_url(url)[1]}


def covered(url):
    return check_url(url)[0]["covered"]


# ---------- lists ----------

def test_lists_load():
    ranks = well_known_ranks()
    assert 9_000 < len(ranks) <= 10_000
    assert ranks["google.com"] == 1
    assert "weebly.com" in shared_hosting()
    assert "google.com" not in shared_hosting()  # handled by user-content subdomains


# ---------- well-known check ----------

@pytest.mark.parametrize("url", ["https://google.com", "https://github.com",
                                 "https://chat.openai.com", "https://web.whatsapp.com",
                                 "https://amazon.de"])
def test_well_known_domains_are_covered(url):
    assert covered(url)


def test_shared_hosting_subdomain_not_covered():
    assert not covered("https://my-shop.weebly.com")
    assert "shared_hosting" in ids("https://my-shop.weebly.com")
    assert covered("https://weebly.com")  # the platform itself is fine


def test_user_content_subdomain_not_covered():
    url = "https://docs.google.com/forms/d/abc/viewform"
    assert not covered(url) and "user_content" in ids(url)
    assert covered("https://mail.google.com")


def test_unknown_domain_not_listed():
    well_known, _ = check_url("https://r26ifh.webwave.dev/")
    assert not well_known["listed"] and well_known["rank"] is None


# ---------- warnings ----------

@pytest.mark.parametrize("url, expected", [
    ("http://192.168.1.5/login", "ip_address"),
    ("https://xn--pple-43d.com", "punycode"),
    ("https://user@evil.example", "at_symbol"),
    ("https://paypal-login-verify.xyz/account", "brand_in_domain"),
    ("https://paypal.com.secure-check.ru/signin", "brand_in_domain"),
    ("https://g00gle.com", "lookalike_domain"),
    ("https://amaz0n-deals.net", "lookalike_domain"),
    ("https://bit.ly/abc", "shortener"),
    ("https://www.google.com/url?q=https://evil.example/x", "redirect"),
    ("https://evil.example/go/https://other.example/login", "redirect"),
    ("https://files.example.org/invoice.exe", "risky_file"),
    ("https://example.org:8443/", "unusual_port"),
    ("https://foo.github.io/paypal/login", "brand_in_path"),
    ("https://foo.github.io/", "hosted_platform"),
    ("http://example.org", "no_https"),
])
def test_warning_fires(url, expected):
    assert expected in ids(url)


@pytest.mark.parametrize("url", [
    "https://www.paypal.com/signin",   # official brand domain
    "https://outlookindia.com",        # well-known domain is trusted with its own name
    "https://apply-now.com",           # 'apply' is not a typo of 'apple'
    "https://github.com/login",        # words on a well-known domain are not suspicious
    "https://example.org/a//b",        # double slash without a domain is no redirect
    "example.org",                     # no scheme typed: no 'http' warning
])
def test_no_false_alarm(url):
    found = ids(url)
    assert not found & {"brand_in_domain", "lookalike_domain", "suspicious_words",
                        "redirect", "no_https"}


@pytest.mark.parametrize("url", [
    # login pages that send you back to the same site after signing in
    "https://www.facebook.com/login/?next=https%3A%2F%2Fwww.facebook.com%2F",
    "https://accounts.google.com/ServiceLogin?continue=https://mail.google.com/mail/",
    "https://www.amazon.com/ap/signin?openid.return_to=https://www.amazon.com/",
    "https://m.facebook.com/l/https://www.facebook.com/groups",
])
def test_same_site_redirect_is_not_a_warning(url):
    assert "redirect" not in ids(url)


@pytest.mark.parametrize("url", [
    "https://www.facebook.com/login/?next=https%3A%2F%2Fevil.example%2Flogin",
    "https://www.facebook.com/login/?next=https://facebook.com.evil.io/x",  # look-alike host
    "https://www.google.com/url?q=www.other-site.com/login",
    "https://example.org/go?to=https://",                                   # unparseable target
])
def test_other_site_redirect_still_warns(url):
    assert "redirect" in ids(url)


def test_warnings_sorted_by_severity():
    order = {"high": 0, "medium": 1, "low": 2}
    warnings = check_url("http://user@192.168.1.5:8080/login/verify.exe")[1]
    assert [order[w["severity"]] for w in warnings] == sorted(order[w["severity"]] for w in warnings)


def test_list_blockers():
    assert list_is_blocked([{"id": "x", "severity": "high", "text": ""}])
    assert list_is_blocked([{"id": "shortener", "severity": "medium", "text": ""}])
    assert not list_is_blocked([{"id": "no_https", "severity": "low", "text": ""}])


def test_levenshtein():
    assert levenshtein("paypal", "paypal") == 0
    assert levenshtein("paypa", "paypal") == 1
    assert levenshtein("kitten", "sitting") == 3

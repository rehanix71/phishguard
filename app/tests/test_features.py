"""Unit tests for features.py (fixed inputs -> expected outputs)."""

import pytest

from features import (FEATURE_NAMES, extract_features, normalize_host, parse_host,
                      shannon_entropy)

STATS = {"suffix_legit_prob": {"com": 0.9}, "suffix_default": 0.5, "char_prob": {}}


def feats(url):
    return dict(zip(FEATURE_NAMES, extract_features(url, STATS)))


def test_feature_count_and_order():
    assert len(extract_features("https://www.example.com", STATS)) == len(FEATURE_NAMES) == 17


def test_normalization_gives_same_features():
    a = extract_features("HTTPS://www.Example.com:8080/login?id=1", STATS)
    b = extract_features("example.com", STATS)
    assert a == b
    assert normalize_host("http://WWW.Site.co.uk/path") == "site.co.uk"
    assert normalize_host("http://[abc") == ""


@pytest.mark.parametrize("host, sub, domain, suffix, registered", [
    ("example.com", "", "example", "com", "example.com"),
    ("a.b.site.co.uk", "a.b", "site", "co.uk", "site.co.uk"),
    ("docs.google.com", "docs", "google", "com", "google.com"),
    # PSL private suffix: each github.io user is their own registered domain
    ("foo.github.io", "", "foo", "github.io", "foo.github.io"),
    ("localhost", "", "localhost", "", ""),
])
def test_parse_host(host, sub, domain, suffix, registered):
    p = parse_host(host)
    assert (p["subdomain"], p["domain"], p["suffix"], p["registered"]) == (sub, domain, suffix, registered)


def test_co_uk_counts_one_subdomain_not_two():
    f = feats("https://login.site.co.uk")
    assert f["NoOfSubDomain"] == 1 and f["SuffixLength"] == len("co.uk")


def test_ip_and_punycode():
    f = feats("http://192.168.1.10/admin")
    assert f["IsDomainIP"] == 1 and f["SuffixLength"] == 0 and f["RegisteredDomainLength"] == 0
    assert parse_host("192.168.1.10")["is_ip"]
    assert feats("https://xn--pple-43d.com")["IsPunycode"] == 1


def test_char_continuation_example():
    # 'ethereum-uma.com' -> core 'ethereum-uma' -> (8 + 0 + 1) / 12 = 0.75
    assert feats("http://ethereum-uma.com")["CharContinuationRate"] == pytest.approx(0.75)


def test_new_domain_features():
    f = feats("https://shop.example.co.uk")
    assert f["RegisteredDomainLength"] == len("example.co.uk")
    assert f["SubdomainLength"] == len("shop")
    assert f["DomainEntropy"] == pytest.approx(shannon_entropy("example"))


def test_entropy():
    assert shannon_entropy("") == 0.0
    assert shannon_entropy("aaaa") == 0.0
    assert shannon_entropy("ab") == pytest.approx(1.0)
    assert shannon_entropy("x7qk2p9z") > shannon_entropy("google")


def test_suffix_statistic_and_unknown_suffix():
    assert feats("https://example.com")["SuffixLegitimateProb"] == 0.9
    assert feats("https://example.zzzz")["SuffixLegitimateProb"] == 0.5  # default

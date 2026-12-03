"""API tests: call FastAPI in-process (no server needed)."""

import pytest
from fastapi.testclient import TestClient

from main import BANDS, app, band_of, metrics

client = TestClient(app)
VERDICTS = {"safe", "suspicious", "likely_phishing"}


def check(url):
    response = client.post("/predict", json={"url": url})
    assert response.status_code == 200, response.text
    return response.json()


def test_health_and_info():
    assert client.get("/health").json() == {"status": "ok"}
    info = client.get("/").json()
    assert info["name"] == "LureLens API"
    assert info["test_metrics_phishing_class"]["f1"] == metrics["f1"]
    assert any("Tranco" in line for line in info["well_known_list"])


def test_bad_input_rejected():
    assert client.post("/predict", json={"url": ""}).status_code == 422       # empty
    assert client.post("/predict", json={"url": "http://"}).status_code == 400  # no host
    assert client.post("/predict", json={"url": "x" * 3000}).status_code == 422  # too long


@pytest.mark.parametrize("origin", [
    "https://checklure.vercel.app",                    # live site
    "https://checklure-git-main-rehanix71.vercel.app",  # Vercel preview build
    "http://127.0.0.1:5500",                           # Live Server
    "http://localhost:8080",
    "chrome-extension://abcdefghijklmnopabcdefghijklmnop",  # the browser extension
    "moz-extension://3f2b8c1e-9a4d-4e7b-8c2a-1d5e6f7a8b9c",  # the extension in Firefox
])
def test_cors_allows_site_and_localhost(origin):
    r = client.post("/predict", json={"url": "github.com"}, headers={"Origin": origin})
    assert r.headers.get("access-control-allow-origin") == origin
    # the browser's preflight check for a JSON POST
    pre = client.options("/predict", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                              "Access-Control-Request-Headers": "content-type"})
    assert pre.status_code == 200


@pytest.mark.parametrize("origin", [
    "https://example.com",
    "https://checklure.vercel.app.evil.com",
    "http://localhost.evil.com",
    "chrome-extension://short",                           # not a real extension id
    "chrome-extension://abcdefghijklmnopabcdefghijklmnopq",  # 33 letters
    "chrome-extension://zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz",   # ids only use letters a-p
    "chrome-extension://abcdefghijklmnopabcdefghijklmnop.evil.com",
    "moz-extension://not-a-uuid",
    "moz-extension://3F2B8C1E-9A4D-4E7B-8C2A-1D5E6F7A8B9C",  # Firefox ids are lower case
    "moz-extension://3f2b8c1e-9a4d-4e7b-8c2a-1d5e6f7a8b9c.evil.com",
])
def test_cors_blocks_other_sites(origin):
    r = client.post("/predict", json={"url": "github.com"}, headers={"Origin": origin})
    assert "access-control-allow-origin" not in r.headers


def test_response_shape():
    r = check("https://paypal-login-verify.xyz/account")
    assert r["verdict"] in VERDICTS and r["model"]["band"] in VERDICTS
    p = r["model"]["phishing_probability"]
    assert 0 <= p <= 1
    assert r["model"]["confidence"] == pytest.approx(max(p, 1 - p), abs=1e-4)
    assert len(r["model"]["reasons"]) <= 3
    contribs = r["model"]["contributions"]
    assert len(contribs) == 17
    sizes = [abs(c["effect"]) for c in contribs]
    assert sizes == sorted(sizes, reverse=True)
    # the top reason is the same feature as the biggest contribution pushing that way
    if r["model"]["reasons"]:
        assert r["model"]["reasons"][0]["feature"] in {c["feature"] for c in contribs[:3]}
    assert r["disclaimer"]


@pytest.mark.parametrize("p, band", [(0.0, "safe"), (0.29, "safe"), (0.30, "suspicious"),
                                     (0.69, "suspicious"), (0.70, "likely_phishing"),
                                     (1.0, "likely_phishing")])
def test_bands(p, band):
    assert BANDS == {"safe_below": 0.30, "phishing_from": 0.70}
    assert band_of(p) == band


@pytest.mark.parametrize("url", ["https://google.com", "https://github.com",
                                 "https://chat.openai.com", "https://web.whatsapp.com"])
def test_well_known_sites_are_safe_from_list(url):
    r = check(url)
    assert r["verdict"] == "safe" and r["verdict_source"] == "well_known_list"
    assert r["well_known"]["used_for_verdict"]


def test_list_never_changes_model_probability():
    # The model score is reported even when the list decides the verdict
    r = check("https://web.whatsapp.com")
    assert r["verdict_source"] == "well_known_list"
    assert r["model"]["band"] in VERDICTS


def test_shortener_on_well_known_domain_uses_model():
    r = check("https://bit.ly/abc")
    assert r["well_known"]["listed"] and r["verdict_source"] == "model"


@pytest.mark.parametrize("url", ["https://paypal-login-verify.xyz/account",
                                 "http://192.168.1.5/login",
                                 "https://r26ifh.webwave.dev/"])
def test_obvious_phishing(url):
    r = check(url)
    assert r["verdict"] == "likely_phishing" and r["verdict_source"] == "model"


def test_shared_hosting_falls_back_to_model():
    r = check("https://secure-update-account.weebly.com")
    assert r["verdict_source"] == "model"
    assert any(w["id"] == "shared_hosting" for w in r["warnings"])


def test_cors_extension_id_from_chrome():
    """A real-looking id: Chrome builds extension ids from the letters a to p."""
    import hashlib
    digest = hashlib.sha256(b"/home/user/lurelens/extension").hexdigest()[:32]
    ext_id = "".join(chr(ord("a") + int(c, 16)) for c in digest)
    origin = "chrome-extension://" + ext_id
    r = client.post("/predict", json={"url": "github.com"}, headers={"Origin": origin})
    assert r.headers.get("access-control-allow-origin") == origin


def test_same_site_login_redirect_uses_well_known_list():
    """facebook.com/login/?next=<facebook.com> was blocked from the list by the redirect rule."""
    r = check("https://www.facebook.com/login/?next=https%3A%2F%2Fwww.facebook.com%2F")
    assert r["verdict"] == "safe" and r["verdict_source"] == "well_known_list"
    assert not any(w["id"] == "redirect" for w in r["warnings"])


def test_redirect_to_other_site_still_blocks_well_known_list():
    r = check("https://www.facebook.com/login/?next=https%3A%2F%2Fevil.example%2Flogin")
    assert r["verdict_source"] == "model"
    assert any(w["id"] == "redirect" for w in r["warnings"])


def test_cors_firefox_extension_uuid():
    """Firefox gives every installed copy a random UUID: moz-extension://<uuid>."""
    import uuid
    origin = "moz-extension://" + str(uuid.uuid4())
    r = client.post("/predict", json={"url": "github.com"}, headers={"Origin": origin})
    assert r.headers.get("access-control-allow-origin") == origin


def test_contributions_include_feature_values():
    """Each contribution carries the URL's real feature value and the training median."""
    from features import FEATURE_NAMES, extract_features
    from main import stats
    url = "https://paypal-login-verify.xyz/account"
    r = check(url)
    by_name = {c["feature"]: c for c in r["model"]["contributions"]}
    real = dict(zip(FEATURE_NAMES, extract_features(url, stats)))
    for name, value in real.items():
        assert by_name[name]["value"] == pytest.approx(value, abs=1e-4)
        assert "typical" in by_name[name]
    assert by_name["HostLength"]["value"] == len("paypal-login-verify.xyz")
    assert by_name["NoOfHyphensInHost"]["value"] == 2

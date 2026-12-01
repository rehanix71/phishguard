"""
test_api.py: call the API in-process (no server needed) and print results.

Run from the app/ folder:
    .venv/bin/python test_api.py
"""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

# 1) Health and info
assert client.get("/health").json() == {"status": "ok"}
print("GET /health -> ok")
print("GET / -> test F1:", client.get("/").json()["test_metrics_phishing_class"]["f1"])

# 2) Bad input is rejected
assert client.post("/predict", json={"url": ""}).status_code == 422       # empty
assert client.post("/predict", json={"url": "http://"}).status_code == 400  # no host
print("Bad inputs rejected: ok")

# 3) CORS header is sent to a browser on another domain
r = client.post("/predict", json={"url": "github.com"},
                headers={"Origin": "https://example.github.io"})
assert r.headers.get("access-control-allow-origin") in ("*", "https://example.github.io")
print("CORS header:", r.headers.get("access-control-allow-origin"))

# 4) Real predictions
for url in ["https://google.com", "https://github.com", "https://www.amazon.com",
            "https://r26ifh.webwave.dev/",                       # phishing (test set)
            "http://citynational.web364.s236.goserver.host"]:   # phishing (test set)
    res = client.post("/predict", json={"url": url}).json()
    print(f"\n{url}\n  -> {res['label']}  (phishing probability {res['phishing_probability']})")
    for reason in res["reasons"]:
        print(f"     {reason['effect']:+.3f}  {reason['text']}")

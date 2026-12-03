"""The animated flow's saved answers (docs/flow-samples.js) and the offline page
(docs/flow.html) must match the current API, flow.js and flow.css.
If this fails, run:  app/.venv/bin/python tools/build_flow.py"""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_flow", ROOT / "tools" / "build_flow.py")
build_flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_flow)

MESSAGE = "out of date: run app/.venv/bin/python tools/build_flow.py"


def test_flow_samples_match_the_api():
    saved = (ROOT / "docs" / "flow-samples.js").read_text(encoding="utf-8")
    assert saved == build_flow.build_samples(), "docs/flow-samples.js " + MESSAGE


def test_flow_html_is_up_to_date():
    saved = (ROOT / "docs" / "flow.html").read_text(encoding="utf-8")
    assert saved == build_flow.build_html(build_flow.build_samples()), "docs/flow.html " + MESSAGE


def test_examples_match_flow_js():
    """The example buttons in flow.js and the saved answers use the same URLs."""
    js = (ROOT / "docs" / "flow.js").read_text(encoding="utf-8")
    urls = re.findall(r'\{ url: "([^"]+)"', js)
    assert urls == build_flow.EXAMPLE_URLS


def test_examples_cover_all_three_verdicts():
    from fastapi.testclient import TestClient
    from main import app
    client = TestClient(app)
    got = [client.post("/predict", json={"url": u}).json() for u in build_flow.EXAMPLE_URLS]
    assert [(d["verdict"], d["verdict_source"]) for d in got] == [
        ("likely_phishing", "model"), ("safe", "well_known_list"), ("suspicious", "model")]


def test_offline_page_loads_nothing_from_the_web():
    html = (ROOT / "docs" / "flow.html").read_text(encoding="utf-8")
    assert not re.search(r'<(script|link)[^>]+(src|href)=', html)
    assert "url(http" not in html and "@import" not in html

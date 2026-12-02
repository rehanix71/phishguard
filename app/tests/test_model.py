"""Tests for the saved model file and its metrics."""

from pathlib import Path

import joblib

from features import FEATURE_NAMES

MODEL_DIR = Path(__file__).parent.parent / "model"


def test_model_file_is_small():
    assert (MODEL_DIR / "lurelens_model.joblib").stat().st_size < 25 * 1e6


def test_bundle_matches_features():
    bundle = joblib.load(MODEL_DIR / "lurelens_model.joblib")
    assert bundle["features"] == FEATURE_NAMES
    assert len(bundle["baseline"]) == len(FEATURE_NAMES)
    assert bundle["phish_class"] == 0
    assert list(bundle["model"].classes_) == [0, 1]


def test_metrics_are_from_a_grouped_split():
    import json
    m = json.loads((MODEL_DIR / "metrics.json").read_text())
    assert "registered domain" in m["split"]
    assert 0 < m["pr_auc"] <= 1
    assert m["calibration"]["method"] in {"none", "sigmoid", "isotonic"}

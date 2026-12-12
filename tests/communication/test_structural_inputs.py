"""Checks for the structural-uncertainty and validation additions."""

import dataclasses
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from communication_beliefs.experiments import evaluate, selected_rules
from communication_beliefs.model import Beliefs
from eolie.model import Params

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_default_parameters_reproduce_the_published_calibration():
    beliefs = Beliefs(1.0, 1.0, 0.08, 0.95)
    rule = selected_rules()["current"]
    base = evaluate(beliefs, rule)
    explicit = evaluate(beliefs, rule, Params())
    assert base is not None and explicit is not None
    assert base["loss"] == pytest.approx(explicit["loss"], rel=0, abs=1e-12)


def test_common_shock_rescaling_scales_volatility_only():
    beliefs = Beliefs(0.8, 0.8, 0.08, 0.95)
    rule = selected_rules()["fading"]
    base = evaluate(beliefs, rule)
    p = dataclasses.replace(Params(), sd_z=0.5 * 0.007, sd_g=0.5 * 0.224, sd_m=0.5 * 0.115)
    half = evaluate(beliefs, rule, p)
    assert base is not None and half is not None
    assert half["rate_sd"] == pytest.approx(0.5 * base["rate_sd"], rel=1e-9)
    assert half["loss"] == pytest.approx(0.25 * base["loss"], rel=1e-9)


def test_survey_learner_matches_the_model_update():
    import pandas as pd

    module = _load("communication_survey_validation")
    index = pd.period_range("2000Q1", periods=4, freq="Q")
    out = module.learner(pd.Series([1.0, 0.0, 0.0, 0.0], index=index), 0.08)
    horizon = np.mean([0.95**j for j in range(1, 5)])
    expected = horizon * np.array([0.0, 0.076, 0.076 * 0.874, 0.076 * 0.874**2])
    assert np.allclose(out.to_numpy(), expected)

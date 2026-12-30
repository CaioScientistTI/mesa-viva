"""Tests for non-mechanistic baselines, scale-free compositional metrics,
PRCC sensitivity invariants, and zero-leakage validation separation.
"""

from __future__ import annotations

import numpy as np
import pytest

from mesa_viva.models.baselines import (
    predict_empirical_interp,
    predict_log_quadratic_trend,
    predict_null_d0,
)
from mesa_viva.models.ode_multiscale_niche import PARAMS_INIT_27, BasalHomeostasis12
from mesa_viva.validation.metrics import (
    baseline_skill_score,
    compute_evaluation_metrics,
    jensen_shannon_divergence,
    to_simplex,
)
from mesa_viva.validation.sensitivity import run_prcc_analysis


def test_baselines_exact_shapes_and_non_negativity() -> None:
    t_train = np.array([0.0, 1.0, 2.0, 3.5, 5.0, 7.0])
    y_train = np.array(
        [
            [20.0, 40.0, 0.0],
            [800.0, 3000.0, 1000.0],
            [400.0, 4000.0, 5000.0],
            [150.0, 2000.0, 8000.0],
            [50.0, 1000.0, 3000.0],
            [25.0, 400.0, 500.0],
        ]
    )
    t_test = np.array([2.0, 5.0, 7.0])

    p_null = predict_null_d0(t_train, y_train, t_test)
    p_interp = predict_empirical_interp(t_train, y_train, t_test)
    p_logq = predict_log_quadratic_trend(t_train, y_train, t_test)

    assert p_null.shape == (3, 3)
    assert p_interp.shape == (3, 3)
    assert p_logq.shape == (3, 3)
    assert np.all(p_null >= 0.0)
    assert np.all(p_interp >= 0.0)
    assert np.all(p_logq >= 0.0)
    assert np.allclose(p_interp[0], y_train[2])
    assert np.allclose(p_null[2], y_train[0])


def test_compositional_metrics_are_scale_invariant() -> None:
    """Multiplying all abundances by any positive constant per day (e.g. a different
    Martinez scaling anchor) MUST leave compositional L1 and JS divergence unchanged.
    """
    y_true = np.array([[100.0, 400.0, 500.0], [50.0, 200.0, 750.0]])
    y_pred = np.array([[120.0, 380.0, 500.0], [80.0, 220.0, 700.0]])

    m1 = compute_evaluation_metrics(y_true, y_pred, ["A", "B", "C"])
    m2 = compute_evaluation_metrics(y_true * 3.7, y_pred * 11.2, ["A", "B", "C"])

    assert m1["compositional_l1_mean"] == pytest.approx(m2["compositional_l1_mean"], abs=1e-12)
    assert m1["compositional_js_mean"] == pytest.approx(m2["compositional_js_mean"], abs=1e-12)
    assert 0.0 <= float(m1["compositional_js_mean"]) <= 1.0
    assert jensen_shannon_divergence(np.array([0.2, 0.8]), np.array([0.2, 0.8])) == pytest.approx(0.0, abs=1e-12)
    assert np.allclose(to_simplex(y_true).sum(axis=1), 1.0)


def test_coverage_and_skill_score_calculations() -> None:
    y_true = np.array([[10.0, 20.0], [30.0, 40.0]])
    y_pred = np.array([[11.0, 19.0], [29.0, 42.0]])
    lo = np.array([[9.0, 18.0], [25.0, 45.0]])  # 3 out of 4 points covered
    hi = np.array([[12.0, 22.0], [35.0, 50.0]])
    m = compute_evaluation_metrics(y_true, y_pred, ["X", "Y"], lower_90=lo, upper_90=hi)
    assert m["empirical_coverage_90"] == pytest.approx(0.75)
    assert baseline_skill_score(0.2, 0.5) == pytest.approx(0.6)
    assert baseline_skill_score(0.6, 0.5) == pytest.approx(-0.2)


def test_prcc_sensitivity_bounds_and_determinism() -> None:
    d0 = np.array([18.0, 43.0, 0.0, 57.0, 108.0, 0.0, 0.0, 1100.0, 900.0, 4500.0], dtype=float)
    basal = BasalHomeostasis12(
        N0=d0[0], M0=d0[1], M2_0=d0[3], QSC0=d0[4], FAP_stem0=d0[7], FAP_remod0=d0[8], EC0=d0[9]
    )
    y0 = basal.injured_state_vector(d0)
    res1 = run_prcc_analysis(PARAMS_INIT_27, y0, basal, n_samples=40, seed=42)
    res2 = run_prcc_analysis(PARAMS_INIT_27, y0, basal, n_samples=40, seed=42)

    assert res1["n_samples_valid"] == 40
    assert res1["prcc_records"] == res2["prcc_records"]
    for rec in res1["prcc_records"]:
        assert -1.0 <= float(rec["prcc"]) <= 1.0
        assert 0.0 <= float(rec["p_value"]) <= 1.0

"""Non-mechanistic reference baselines required to prevent false claims of predictive skill.

Following Ahlmann-Eltze et al. (Nature Methods, 2025) and the Mesa Viva validation
protocol, mechanistic ODE models are benchmarked against:
1. Null baseline (`null_d0_constant`): predicts uninjured D0 homeostasis at all days.
2. Empirical linear interpolation baseline (`empirical_train_interp`): directly
   interpolates the training study (McKellar) mean trajectory to target query days
   with zero mechanistic equations — testing whether a mechanistic ODE actually
   generalizes better than direct cross-study curve transport.
3. Log-linear ridge trend baseline (`log_linear_trend`): fits a simple log(1+y)
   quadratic polynomial in time per state on training data only.
"""

from __future__ import annotations

import numpy as np


def predict_null_d0(
    train_days: np.ndarray,
    train_matrix: np.ndarray,
    eval_days: np.ndarray,
) -> np.ndarray:
    """Predict Day 0 training abundance for every evaluation day."""
    d0_idx = int(np.argmin(np.abs(train_days - 0.0)))
    d0_vec = train_matrix[d0_idx]
    return np.tile(d0_vec, (len(eval_days), 1))


def predict_empirical_interp(
    train_days: np.ndarray,
    train_matrix: np.ndarray,
    eval_days: np.ndarray,
) -> np.ndarray:
    """Piecewise-linear interpolation of training means (pure statistical curve transport)."""
    n_states = train_matrix.shape[1]
    out = np.zeros((len(eval_days), n_states), dtype=float)
    for j in range(n_states):
        out[:, j] = np.interp(eval_days, train_days, train_matrix[:, j])
    return out


def predict_log_quadratic_trend(
    train_days: np.ndarray,
    train_matrix: np.ndarray,
    eval_days: np.ndarray,
    l2_alpha: float = 0.5,
) -> np.ndarray:
    """Regularized quadratic polynomial in log1p space fitted strictly on training days."""
    # Standardized time features [1, t/7, (t/7)^2]
    x_tr = np.column_stack(
        [np.ones_like(train_days), train_days / 7.0, (train_days / 7.0) ** 2]
    )
    x_ev = np.column_stack(
        [np.ones_like(eval_days), eval_days / 7.0, (eval_days / 7.0) ** 2]
    )
    reg = np.diag([0.0, l2_alpha, l2_alpha])
    n_states = train_matrix.shape[1]
    out = np.zeros((len(eval_days), n_states), dtype=float)
    for j in range(n_states):
        y_log = np.log1p(np.maximum(train_matrix[:, j], 0.0))
        coef = np.linalg.solve(x_tr.T @ x_tr + reg, x_tr.T @ y_log)
        pred_log = x_ev @ coef
        out[:, j] = np.maximum(np.expm1(np.clip(pred_log, -5.0, 15.0)), 0.0)
    return out

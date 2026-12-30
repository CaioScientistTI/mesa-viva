"""Quantitative validation metrics separating absolute, log-scale, compositional,
and uncertainty-calibration performance without hiding failure modes.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr


def to_simplex(mat: np.ndarray) -> np.ndarray:
    """Convert non-negative abundance matrix [n_days, n_states] to row-wise proportions."""
    pos = np.maximum(np.asarray(mat, dtype=float), 0.0)
    sums = pos.sum(axis=1, keepdims=True)
    return np.where(sums > 0.0, pos / np.where(sums > 0.0, sums, 1.0), 0.0)


def jensen_shannon_divergence(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """Compute bounded Jensen-Shannon divergence (base 2, in [0, 1]) between two distributions."""
    p_c = np.clip(p, eps, 1.0)
    q_c = np.clip(q, eps, 1.0)
    p_c = p_c / p_c.sum()
    q_c = q_c / q_c.sum()
    m = 0.5 * (p_c + q_c)
    kl_pm = float(np.sum(p_c * np.log2(p_c / m)))
    kl_qm = float(np.sum(q_c * np.log2(q_c / m)))
    return 0.5 * (kl_pm + kl_qm)


def compute_evaluation_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    state_names: list[str],
    *,
    scale_denominators: np.ndarray | None = None,
    lower_90: np.ndarray | None = None,
    upper_90: np.ndarray | None = None,
) -> dict[str, object]:
    """Compute strict multi-view validation metrics on post-injury or full days.

    Parameters
    ----------
    y_true : array [n_days, n_states]
    y_pred : array [n_days, n_states]
    scale_denominators : optional array [n_states] for normalized MAE (default: max(y_true, axis=0))
    lower_90, upper_90 : optional 90% predictive interval bounds for empirical coverage
    """
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    if yt.shape != yp.shape:
        raise ValueError(f"Shape mismatch: y_true={yt.shape} vs y_pred={yp.shape}")

    if scale_denominators is None:
        denoms = np.maximum(np.max(yt, axis=0), 1.0)
    else:
        denoms = np.maximum(np.asarray(scale_denominators, dtype=float), 1.0)

    abs_err = np.abs(yp - yt)
    nmae_per_state = np.mean(abs_err / denoms[None, :], axis=0)
    log_err = np.log1p(np.maximum(yp, 0.0)) - np.log1p(np.maximum(yt, 0.0))
    log_rmse_per_state = np.sqrt(np.mean(log_err**2, axis=0))

    # Pure compositional metrics (invariant to Martinez 2010 flow-cytometry scaling!)
    p_true = to_simplex(yt)
    p_pred = to_simplex(yp)
    comp_l1_per_day = np.sum(np.abs(p_pred - p_true), axis=1)
    comp_js_per_day = np.array(
        [jensen_shannon_divergence(p_true[i], p_pred[i]) for i in range(len(yt))], dtype=float
    )

    flat_t = yt.ravel()
    flat_p = yp.ravel()
    if np.std(flat_t) > 0 and np.std(flat_p) > 0:
        rho, pval = spearmanr(flat_t, flat_p)
        spearman_val = float(rho) if np.isfinite(rho) else 0.0
        spearman_p = float(pval) if np.isfinite(pval) else 1.0
    else:
        spearman_val, spearman_p = 0.0, 1.0

    # Per-state temporal rank correlation (when >=3 days available)
    per_state_dict: dict[str, dict[str, float | None]] = {}
    for j, name in enumerate(state_names):
        if len(yt) >= 3 and np.std(yt[:, j]) > 1e-12 and np.std(yp[:, j]) > 1e-12:
            s_rho, _ = spearmanr(yt[:, j], yp[:, j])
            s_rho_f: float | None = float(s_rho) if np.isfinite(s_rho) else None
        else:
            s_rho_f = None
        per_state_dict[name] = {
            "nmae": float(nmae_per_state[j]),
            "log_rmse": float(log_rmse_per_state[j]),
            "mae_cells_mm3": float(np.mean(abs_err[:, j])),
            "spearman_temporal": s_rho_f,
        }

    coverage_90: float | None = None
    mean_rel_width_90: float | None = None
    if lower_90 is not None and upper_90 is not None:
        lo = np.asarray(lower_90, dtype=float)
        hi = np.asarray(upper_90, dtype=float)
        inside = (yt >= lo) & (yt <= hi)
        coverage_90 = float(np.mean(inside))
        mean_rel_width_90 = float(np.mean((hi - lo) / denoms[None, :]))

    return {
        "mean_nmae": float(np.mean(nmae_per_state)),
        "mean_log_rmse": float(np.mean(log_rmse_per_state)),
        "compositional_l1_mean": float(np.mean(comp_l1_per_day)),
        "compositional_js_mean": float(np.mean(comp_js_per_day)),
        "spearman_global": spearman_val,
        "spearman_pvalue": spearman_p,
        "empirical_coverage_90": coverage_90,
        "interval_rel_width_90": mean_rel_width_90,
        "per_state": per_state_dict,
    }


def baseline_skill_score(model_error: float, baseline_error: float) -> float:
    """Return 1 - model_error / baseline_error (>0 means model beats baseline)."""
    if baseline_error <= 0.0:
        return 0.0
    return float(1.0 - (model_error / baseline_error))

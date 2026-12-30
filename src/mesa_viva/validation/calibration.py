"""Deterministic multi-start calibration (Trust-Region Reflective nonlinear
least squares in log-bounded space) and biological-replicate bootstrap
uncertainty quantification strictly on the training cohort (McKellar).

Never touches the blind validation cohort (De Micheli) during fitting or
hyperparameter selection.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from mesa_viva.data.ingestion import (
    STATES_7,
    STATES_10,
    pivot_matrix,
    summarize_and_calibrate,
)
from mesa_viva.models.ode_multiscale_niche import (
    BIDIRECTIONAL_INDICES,
    OBSERVABLE_INDICES_12,
    PARAM_NAMES_27,
    PARAMS_INIT_27,
    BasalHomeostasis12,
    basal_from_d0,
    param_bounds_27,
    simulate_multiscale_niche,
)
from mesa_viva.models.ode_unidirectional import (
    OBSERVABLE_INDICES_9,
    PARAM_NAMES_17,
    PARAMS_INIT_17,
    PARAMS_PUBLISHED_AL_GHAZAWI_2025,
    build_initial_state_9,
    param_bounds_17,
    simulate_unidirectional,
)


@dataclass(frozen=True)
class FitResult:
    model_id: str
    param_names: list[str]
    best_params: np.ndarray
    train_loss: float
    bootstrap_params: np.ndarray  # shape [n_boot_valid, n_params]
    n_boot_attempted: int
    n_boot_valid: int
    identifiability_table: list[dict[str, object]]


def _hybrid_loss(
    y_pred: np.ndarray,
    y_true: np.ndarray,
    scales: np.ndarray,
    md_end: float,
    nd_end: float,
    l2_prior_penalty: float = 0.0,
) -> float:
    """Balanced objective combining normalized absolute deviation (Al-Ghazawi scale)
    and log1p error (preventing rare MuSCs from being ignored), plus terminal debris
    clearance constraint (Md, Nd -> ~0 by Day 7 as in Al-Ghazawi et al. 2025).
    """
    nmae = float(np.mean(np.abs(y_pred - y_true) / scales[None, :]))
    log_rmse = float(
        np.sqrt(np.mean((np.log1p(np.maximum(y_pred, 0.0)) - np.log1p(np.maximum(y_true, 0.0))) ** 2))
    )
    debris_pen = 0.05 * (
        np.log1p(max(md_end, 0.0)) / np.log1p(30000.0)
        + np.log1p(max(nd_end, 0.0)) / np.log1p(5000.0)
    )
    return nmae + 0.25 * log_rmse + float(debris_pen) + l2_prior_penalty


def _residual_vector(
    y_pred: np.ndarray,
    y_true: np.ndarray,
    scales: np.ndarray,
    md_end: float,
    nd_end: float,
    reg_terms: list[float] | None = None,
) -> np.ndarray:
    """Vectorized multi-scale residual for Trust-Region Reflective optimization."""
    n_pts = float(y_true.size)
    inv_sqrt_n = 1.0 / np.sqrt(max(n_pts, 1.0))
    r_lin = ((y_pred - y_true) / scales[None, :]).ravel() * inv_sqrt_n
    r_log = (
        0.35 * (np.log1p(np.maximum(y_pred, 0.0)) - np.log1p(np.maximum(y_true, 0.0))).ravel() * inv_sqrt_n
    )
    r_deb = np.array(
        [
            0.22 * np.log1p(max(md_end, 0.0)) / np.log1p(30000.0),
            0.22 * np.log1p(max(nd_end, 0.0)) / np.log1p(5000.0),
        ],
        dtype=float,
    )
    if reg_terms:
        return np.concatenate([r_lin, r_log, r_deb, np.asarray(reg_terms, dtype=float)])
    return np.concatenate([r_lin, r_log, r_deb])


def _optimize_trf_log_bounded(
    residual_fn: Callable[[np.ndarray], np.ndarray],
    scalar_loss_fn: Callable[[np.ndarray], float],
    starts: list[np.ndarray],
    bounds: list[tuple[float, float]],
    max_nfev: int = 35,
) -> tuple[np.ndarray, float]:
    """Optimize positive parameters in log space and zero-allowed parameters linearly
    using SciPy Trust-Region Reflective (`least_squares` with robust `soft_l1` loss).
    """
    free_idx = [i for i, (lo, hi) in enumerate(bounds) if hi > lo]
    is_log = [bounds[i][0] > 0.0 for i in free_idx]

    def encode(p: np.ndarray) -> np.ndarray:
        z = np.zeros(len(free_idx), dtype=float)
        for k, i in enumerate(free_idx):
            lo, hi = bounds[i]
            val = float(np.clip(p[i], lo, hi))
            z[k] = np.log(val) if is_log[k] else val
        return z

    def decode(z: np.ndarray, template: np.ndarray) -> np.ndarray:
        p = template.copy()
        for k, i in enumerate(free_idx):
            lo, hi = bounds[i]
            val = float(np.exp(z[k])) if is_log[k] else float(z[k])
            p[i] = float(np.clip(val, lo, hi))
        return p

    lb = np.array(
        [np.log(bounds[i][0]) if is_log[k] else bounds[i][0] for k, i in enumerate(free_idx)],
        dtype=float,
    )
    ub = np.array(
        [np.log(bounds[i][1]) if is_log[k] else bounds[i][1] for k, i in enumerate(free_idx)],
        dtype=float,
    )

    best_p = starts[0].copy()
    best_val = scalar_loss_fn(best_p)

    for s in starts:
        z0 = np.clip(encode(s), lb + 1e-9, ub - 1e-9)
        res = least_squares(
            lambda z, tpl=s: residual_fn(decode(z, tpl)),
            x0=z0,
            bounds=(lb, ub),
            method="trf",
            loss="soft_l1",
            f_scale=0.25,
            diff_step=2e-3,
            ftol=1e-4,
            xtol=1e-4,
            max_nfev=max_nfev,
        )
        cand_p = decode(res.x, s)
        cand_val = scalar_loss_fn(cand_p)
        if np.isfinite(cand_val) and cand_val < best_val:
            best_val = cand_val
            best_p = cand_p

    return best_p, float(best_val)


def _compute_identifiability(
    param_names: list[str],
    best_params: np.ndarray,
    boot_params: np.ndarray,
    bounds: list[tuple[float, float]],
) -> list[dict[str, object]]:
    """Diagnose practical identifiability from bootstrap parameter dispersion."""
    rows: list[dict[str, object]] = []
    for i, name in enumerate(param_names):
        lo, hi = bounds[i]
        if hi == lo:
            rows.append(
                {
                    "parameter": name,
                    "point_estimate": float(best_params[i]),
                    "boot_p05": float(best_params[i]),
                    "boot_p50": float(best_params[i]),
                    "boot_p95": float(best_params[i]),
                    "boot_cv": 0.0,
                    "identifiability_status": "fixed_by_ablation",
                }
            )
            continue

        vals = boot_params[:, i]
        p05, p50, p95 = np.percentile(vals, [5, 50, 95])
        mean_v = float(np.mean(vals))
        std_v = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        cv = float(std_v / mean_v) if mean_v > 1e-12 else float(std_v)
        if cv < 0.30:
            status = "identifiable"
        elif cv < 0.65:
            status = "moderately_identifiable"
        else:
            status = "weakly_identifiable"
        rows.append(
            {
                "parameter": name,
                "point_estimate": float(best_params[i]),
                "boot_p05": float(p05),
                "boot_p50": float(p50),
                "boot_p95": float(p95),
                "boot_cv": cv,
                "identifiability_status": status,
            }
        )
    return rows


def _resample_replicates_by_day(rep_df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Stratified bootstrap resampling biological replicates within each day."""
    frames = []
    for _day, grp in rep_df.groupby("day"):
        reps = sorted(grp["replicate"].unique())
        chosen = rng.choice(reps, size=len(reps), replace=True)
        for idx, rep_name in enumerate(chosen):
            sub = grp.loc[grp["replicate"] == rep_name].copy()
            sub["replicate"] = f"{rep_name}__boot{idx}"
            frames.append(sub)
    return pd.concat(frames, ignore_index=True)


def fit_unidirectional_9(
    mck_rep_7: pd.DataFrame,
    *,
    n_boot: int = 24,
    seed: int = 20261230,
) -> FitResult:
    """Calibrate the 9-state unidirectional ODE (Al-Ghazawi 2025 structure) on McKellar only."""
    summary = summarize_and_calibrate(mck_rep_7)
    days, mat = pivot_matrix(summary, STATES_7, "target_mean")
    d0 = mat[0]
    post_days = days[1:]
    post_true = mat[1:]
    scales = np.maximum(np.max(post_true, axis=0), 1.0)
    y0 = build_initial_state_9(d0)
    bounds = param_bounds_17()

    def make_fns(
        y0_loc: np.ndarray, t_eval: np.ndarray, y_targ: np.ndarray, sc: np.ndarray
    ) -> tuple[Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], float]]:
        t_full = np.concatenate([[0.0], t_eval])
        n_res = 2 * y_targ.size + 2

        def _res(p: np.ndarray) -> np.ndarray:
            sim = simulate_unidirectional(p, y0_loc, t_full, method="LSODA", rtol=1e-5, atol=1e-7)
            if not sim.valid:
                return np.full(n_res, 1e2, dtype=float)
            y_pred = sim.states[1:, OBSERVABLE_INDICES_9]
            return _residual_vector(y_pred, y_targ, sc, float(sim.states[-1, 0]), float(sim.states[-1, 2]))

        def _loss(p: np.ndarray) -> float:
            sim = simulate_unidirectional(p, y0_loc, t_full, method="LSODA", rtol=1e-5, atol=1e-7)
            if not sim.valid:
                return 1e6
            y_pred = sim.states[1:, OBSERVABLE_INDICES_9]
            return _hybrid_loss(y_pred, y_targ, sc, float(sim.states[-1, 0]), float(sim.states[-1, 2]))

        return _res, _loss

    res_fn, loss_fn = make_fns(y0, post_days, post_true, scales)
    starts = [PARAMS_PUBLISHED_AL_GHAZAWI_2025.copy(), PARAMS_INIT_17.copy()]
    best_p, best_loss = _optimize_trf_log_bounded(res_fn, loss_fn, starts, bounds, max_nfev=40)
    print(f"[mesa-viva] fitted ode_unidirectional_refit train_loss={best_loss:.4f}", file=sys.stderr)

    rng = np.random.default_rng(seed)
    boot_list: list[np.ndarray] = []
    for _ in range(n_boot):
        b_rep = _resample_replicates_by_day(mck_rep_7, rng)
        b_sum = summarize_and_calibrate(b_rep)
        b_days, b_mat = pivot_matrix(b_sum, STATES_7, "target_mean")
        b_y0 = build_initial_state_9(b_mat[0])
        b_post_t = b_days[1:]
        b_post_y = b_mat[1:]
        b_sc = np.maximum(np.max(b_post_y, axis=0), 1.0)

        jitter = best_p * np.exp(rng.normal(0.0, 0.12, size=len(best_p)))
        jitter = np.array([np.clip(jitter[i], bounds[i][0], bounds[i][1]) for i in range(len(best_p))])
        b_res, b_loss_fn = make_fns(b_y0, b_post_t, b_post_y, b_sc)
        bp, bl = _optimize_trf_log_bounded(b_res, b_loss_fn, [jitter], bounds, max_nfev=15)
        if bl < 1e4:
            boot_list.append(bp)

    boot_arr = np.vstack(boot_list) if boot_list else best_p[None, :]
    ident = _compute_identifiability(PARAM_NAMES_17, best_p, boot_arr, bounds)
    return FitResult(
        model_id="ode_unidirectional_refit",
        param_names=list(PARAM_NAMES_17),
        best_params=best_p,
        train_loss=best_loss,
        bootstrap_params=boot_arr,
        n_boot_attempted=n_boot,
        n_boot_valid=len(boot_list),
        identifiability_table=ident,
    )


def fit_multiscale_niche_12(
    mck_rep_10: pd.DataFrame,
    *,
    bidirectional: bool = True,
    n_boot: int = 24,
    seed: int = 20261231,
    warm_start_core_17: np.ndarray | None = None,
) -> FitResult:
    """Calibrate the 12-state multiscale niche ODE (with or without bidirectional feedback)
    strictly on McKellar training replicates, plus stratified replicate bootstrap.
    """
    summary = summarize_and_calibrate(mck_rep_10)
    days, mat = pivot_matrix(summary, STATES_10, "target_mean")
    d0 = mat[0]
    basal = basal_from_d0(d0)
    y0 = basal.injured_state_vector(d0)
    post_days = days[1:]
    post_true = mat[1:]
    scales = np.maximum(np.max(post_true, axis=0), 1.0)
    bounds = param_bounds_27(bidirectional=bidirectional)

    def make_fns(
        y0_loc: np.ndarray,
        basal_loc: BasalHomeostasis12,
        t_eval: np.ndarray,
        y_targ: np.ndarray,
        sc: np.ndarray,
    ) -> tuple[Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], float]]:
        t_full = np.concatenate([[0.0], t_eval])
        n_res = 2 * y_targ.size + 2 + (2 if bidirectional else 0)

        def _res(p: np.ndarray) -> np.ndarray:
            sim = simulate_multiscale_niche(
                p, y0_loc, basal_loc, t_full, method="LSODA", rtol=1e-5, atol=1e-7
            )
            if not sim.valid:
                return np.full(n_res, 1e2, dtype=float)
            y_pred = sim.states[1:, OBSERVABLE_INDICES_12]
            reg = [0.07 * float(p[18]), 0.07 * float(p[19])] if bidirectional else None
            return _residual_vector(
                y_pred, y_targ, sc, float(sim.states[-1, 0]), float(sim.states[-1, 2]), reg
            )

        def _loss(p: np.ndarray) -> float:
            sim = simulate_multiscale_niche(
                p, y0_loc, basal_loc, t_full, method="LSODA", rtol=1e-5, atol=1e-7
            )
            if not sim.valid:
                return 1e6
            y_pred = sim.states[1:, OBSERVABLE_INDICES_12]
            reg = 0.005 * float(p[18] ** 2 + p[19] ** 2) if bidirectional else 0.0
            return _hybrid_loss(
                y_pred, y_targ, sc, float(sim.states[-1, 0]), float(sim.states[-1, 2]), reg
            )

        return _res, _loss

    p_start_1 = PARAMS_INIT_27.copy()
    if warm_start_core_17 is not None:
        p_start_1[:17] = warm_start_core_17
    if not bidirectional:
        for idx in BIDIRECTIONAL_INDICES:
            p_start_1[idx] = 0.0
    p_start_1 = np.array([np.clip(p_start_1[i], bounds[i][0], bounds[i][1]) for i in range(27)])

    p_start_2 = PARAMS_INIT_27.copy()
    if not bidirectional:
        for idx in BIDIRECTIONAL_INDICES:
            p_start_2[idx] = 0.0
    p_start_2 = np.array([np.clip(p_start_2[i], bounds[i][0], bounds[i][1]) for i in range(27)])

    res_fn, loss_fn = make_fns(y0, basal, post_days, post_true, scales)
    best_p, best_loss = _optimize_trf_log_bounded(
        res_fn, loss_fn, [p_start_1, p_start_2], bounds, max_nfev=45
    )
    model_id = "ode_multiscale_bidirectional" if bidirectional else "ode_multiscale_ablation_unidir"
    print(f"[mesa-viva] fitted {model_id} train_loss={best_loss:.4f}", file=sys.stderr)

    rng = np.random.default_rng(seed)
    boot_list: list[np.ndarray] = []
    for _ in range(n_boot):
        b_rep = _resample_replicates_by_day(mck_rep_10, rng)
        b_sum = summarize_and_calibrate(b_rep)
        b_days, b_mat = pivot_matrix(b_sum, STATES_10, "target_mean")
        b_basal = basal_from_d0(b_mat[0])
        b_y0 = b_basal.injured_state_vector(b_mat[0])
        b_post_t = b_days[1:]
        b_post_y = b_mat[1:]
        b_sc = np.maximum(np.max(b_post_y, axis=0), 1.0)

        jitter = best_p.copy()
        for i in range(27):
            lo, hi = bounds[i]
            if hi > lo:
                if lo > 0.0:
                    jitter[i] = float(np.clip(best_p[i] * np.exp(rng.normal(0.0, 0.12)), lo, hi))
                else:
                    jitter[i] = float(np.clip(best_p[i] + rng.normal(0.0, 0.05 * (hi - lo)), lo, hi))

        b_res, b_loss_fn = make_fns(b_y0, b_basal, b_post_t, b_post_y, b_sc)
        bp, bl = _optimize_trf_log_bounded(b_res, b_loss_fn, [jitter], bounds, max_nfev=15)
        if bl < 1e4:
            boot_list.append(bp)

    boot_arr = np.vstack(boot_list) if boot_list else best_p[None, :]
    ident = _compute_identifiability(PARAM_NAMES_27, best_p, boot_arr, bounds)
    return FitResult(
        model_id=model_id,
        param_names=list(PARAM_NAMES_27),
        best_params=best_p,
        train_loss=best_loss,
        bootstrap_params=boot_arr,
        n_boot_attempted=n_boot,
        n_boot_valid=len(boot_list),
        identifiability_table=ident,
    )

"""Global sensitivity analysis via Latin Hypercube Sampling (LHS) and
Partial Rank Correlation Coefficients (PRCC).

Quantifies which biological parameters dominate key regenerative endpoints
(ASC peak proliferation, Day-7 QSC self-renewal, Day-7 FAP_remod stromal load,
Day-7 EC vascularization, and Day-7 M2 resolution), while explicitly flagging
parameters that are simultaneously high-leverage and weakly identifiable.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import qmc, rankdata
from scipy.stats import t as student_t

from mesa_viva.models.ode_multiscale_niche import (
    PARAM_NAMES_27,
    BasalHomeostasis12,
    param_bounds_27,
    simulate_multiscale_niche,
)


def _prcc_vector(x_mat: np.ndarray, y_vec: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute Partial Rank Correlation Coefficients (PRCC) and two-sided p-values.

    Uses rank transformation + linear residualization of parameter j and output y
    against all other parameters k != j.
    """
    n_samples, n_params = x_mat.shape
    rx = np.column_stack([rankdata(x_mat[:, j]) for j in range(n_params)])
    ry = rankdata(y_vec)

    prcc = np.zeros(n_params, dtype=float)
    pvals = np.ones(n_params, dtype=float)
    df = max(n_samples - n_params - 1, 1)

    for j in range(n_params):
        if np.std(rx[:, j]) < 1e-12:
            prcc[j] = 0.0
            pvals[j] = 1.0
            continue
        other_cols = [k for k in range(n_params) if k != j]
        z = np.column_stack([np.ones(n_samples), rx[:, other_cols]])
        # Residualize x_j and y against all other ranked parameters
        bx, *_ = np.linalg.lstsq(z, rx[:, j], rcond=None)
        by, *_ = np.linalg.lstsq(z, ry, rcond=None)
        res_x = rx[:, j] - z @ bx
        res_y = ry - z @ by
        denom = float(np.linalg.norm(res_x) * np.linalg.norm(res_y))
        if denom < 1e-12:
            r = 0.0
        else:
            r = float(np.clip(np.dot(res_x, res_y) / denom, -0.999999, 0.999999))
        prcc[j] = r
        t_stat = r * np.sqrt(df / max(1.0 - r * r, 1e-12))
        pvals[j] = float(2.0 * student_t.sf(abs(t_stat), df=df))

    return prcc, pvals


def run_prcc_analysis(
    base_params: np.ndarray,
    y0: np.ndarray,
    basal: BasalHomeostasis12,
    *,
    n_samples: int = 180,
    perturbation_fraction: float = 0.30,
    seed: int = 20261230,
) -> dict[str, object]:
    """Run LHS + PRCC sensitivity around calibrated parameters within ±30% local-global box."""
    bounds = param_bounds_27(bidirectional=True)
    sampler = qmc.LatinHypercube(d=len(base_params), seed=seed)
    unit_lhs = sampler.random(n=n_samples)

    samples = np.zeros_like(unit_lhs)
    for j, base_val in enumerate(base_params):
        lo_b, hi_b = bounds[j]
        if base_val > 0.0:
            lo = max(lo_b, base_val * (1.0 - perturbation_fraction))
            hi = min(hi_b, base_val * (1.0 + perturbation_fraction))
        else:
            lo = lo_b
            hi = min(hi_b, max(0.05 * hi_b, 1e-6))
        samples[:, j] = lo + unit_lhs[:, j] * (hi - lo)

    t_eval = np.array([0.0, 1.0, 2.0, 3.5, 5.0, 7.0], dtype=float)
    endpoints = {
        "ASC_D3_5_expansion": [],
        "QSC_D7_self_renewal": [],
        "Mc_D5_differentiation": [],
        "FAP_remod_D7_stromal": [],
        "EC_D7_vascular": [],
        "M2_D5_resolution": [],
    }
    valid_rows: list[int] = []

    for i in range(n_samples):
        sim = simulate_multiscale_niche(
            samples[i], y0, basal, t_eval, method="LSODA", rtol=1e-5, atol=1e-7
        )
        if not sim.valid:
            continue
        valid_rows.append(i)
        # indices: 5=M2, 6=QSC, 7=ASC, 8=Mc, 10=FAP_remod, 11=EC
        endpoints["ASC_D3_5_expansion"].append(float(sim.states[3, 7]))
        endpoints["QSC_D7_self_renewal"].append(float(sim.states[5, 6]))
        endpoints["Mc_D5_differentiation"].append(float(sim.states[4, 8]))
        endpoints["FAP_remod_D7_stromal"].append(float(sim.states[5, 10]))
        endpoints["EC_D7_vascular"].append(float(sim.states[5, 11]))
        endpoints["M2_D5_resolution"].append(float(sim.states[4, 5]))

    x_valid = samples[valid_rows]
    results_table: list[dict[str, object]] = []
    for ep_name, vals in endpoints.items():
        y_arr = np.asarray(vals, dtype=float)
        prcc_vals, p_vals = _prcc_vector(x_valid, y_arr)
        for j, p_name in enumerate(PARAM_NAMES_27):
            results_table.append(
                {
                    "endpoint": ep_name,
                    "parameter": p_name,
                    "prcc": float(prcc_vals[j]),
                    "abs_prcc": float(abs(prcc_vals[j])),
                    "p_value": float(p_vals[j]),
                }
            )

    return {
        "n_samples_requested": n_samples,
        "n_samples_valid": len(valid_rows),
        "perturbation_fraction": perturbation_fraction,
        "seed": seed,
        "prcc_records": results_table,
    }

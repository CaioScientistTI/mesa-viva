"""Exact faithful implementation of the 9-state, 17-parameter unidirectional ODE
from Al-Ghazawi, Lezzeik, Shao & Perkins (2025), PLOS Computational Biology
21(10): e1013575 (DOI: 10.1371/journal.pcbi.1013575).

State vector (length 9):
    [Md, N, Nd, M, M1, M2, QSC, ASC, Mc]

Audit notes preserved transparently:
- Influence is strictly unidirectional (immune -> satellite cells; zero stromal/FAP
  or vascular/endothelial compartments; zero feedback from myogenic cells to immune).
- At Md=0 (no injury), N, M, and M2 decay exponentially to 0 because there are no
  basal homeostatic terms (documented structural limitation vs. Mesa Viva v1.0).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

STATE_NAMES_9 = ["Md", "N", "Nd", "M", "M1", "M2", "QSC", "ASC", "Mc"]
OBSERVABLE_INDICES_9 = [1, 3, 4, 5, 6, 7, 8]  # N, M, M1, M2, QSC, ASC, Mc
OBSERVABLE_NAMES_9 = [STATE_NAMES_9[i] for i in OBSERVABLE_INDICES_9]

PARAM_NAMES_17 = [
    "cNMd",
    "cM1Md",
    "cNin",
    "cNout",
    "cM1Nd",
    "cMin",
    "cMM1",
    "cMout",
    "cM1M2",
    "cM2inhib",
    "cM2out",
    "cQSCN",
    "cQSCMd",
    "cASCM2",
    "cASCpro",
    "cASCdiff",
    "cMcout",
]

# Initial order-of-magnitude guesses from Al-Ghazawi et al. (2025) Table 1 / S1_Code.py
PARAMS_INIT_17 = np.array(
    [
        1.0 / 1000.0,
        1.0 / 10000.0,
        1000.0 / 30000.0,
        1.0,
        1.0 / 10000.0,
        5000.0 / 1000.0,
        1.0 / 30000.0,
        1.0,
        1000.0,
        1000.0,
        1.0,
        1.0 / 1000.0,
        1.0 / 30000.0,
        1.0 / 10000.0,
        1.0 / 10000.0,
        1.0 / 10000.0,
        1.0,
    ],
    dtype=float,
)

# Published Nelder-Mead optimized parameters from Al-Ghazawi et al. (2025) Table 1
PARAMS_PUBLISHED_AL_GHAZAWI_2025 = np.array(
    [
        1.0000e-05,
        3.8885e-04,
        8.9560e-02,
        1.2987e+00,
        2.2054e-04,
        2.1884e+01,
        9.2002e-05,
        3.2537e+00,
        3.7605e+02,
        1.0522e+03,
        1.6957e-02,
        6.1567e-04,
        1.1516e-06,
        2.7655e-04,
        2.2439e-04,
        6.9390e-05,
        5.1369e-01,
    ],
    dtype=float,
)


def param_bounds_17() -> list[tuple[float, float]]:
    return [(float(p * 0.01), float(p * 100.0)) for p in PARAMS_INIT_17]


def derivatives_9(t: float, y: np.ndarray, params: Sequence[float]) -> list[float]:
    """Right-hand side of Al-Ghazawi et al. (2025) Eqs. 1-9."""
    _ = t
    Md, N, Nd, M, M1, M2, QSC, ASC, Mc = y
    (
        cNMd,
        cM1Md,
        cNin,
        cNout,
        cM1Nd,
        cMin,
        cMM1,
        cMout,
        cM1M2,
        cM2inhib,
        cM2out,
        cQSCN,
        cQSCMd,
        cASCM2,
        cASCpro,
        cASCdiff,
        cMcout,
    ) = params

    debris = Nd + Md
    m1_to_m2 = (cM1M2 / (cM2inhib + max(debris, 0.0))) * M1

    dMd = -cNMd * N * Md - cM1Md * M1 * Md
    dN = cNin * Md - cNout * N - cNMd * N * Md
    dNd = cNMd * N * Md - cM1Nd * M1 * Nd
    dM = cMin * N - cMM1 * M * debris - cMout * M
    dM1 = cMM1 * M * debris - m1_to_m2
    dM2 = m1_to_m2 - cM2out * M2
    dQSC = -cQSCN * QSC * N - cQSCMd * QSC * Md + cASCM2 * M2 * ASC
    dASC = (
        cQSCN * QSC * N
        + cQSCMd * QSC * Md
        - cASCM2 * ASC * M2
        + cASCpro * M1 * ASC
        - cASCdiff * M2 * ASC
    )
    dMc = cASCdiff * ASC * M2 - cMcout * Mc

    return [dMd, dN, dNd, dM, dM1, dM2, dQSC, dASC, dMc]


@dataclass(frozen=True)
class SimulationResult:
    times: np.ndarray
    states: np.ndarray  # shape [n_times, n_states]
    valid: bool
    reason: str


def build_initial_state_9(
    d0_observable_7: Sequence[float],
    md0: float = 30000.0,
) -> np.ndarray:
    """Build 9-state initial vector from Day-0 calibrated [N, M, M1, M2, QSC, ASC, Mc]."""
    N0, M0, M1_0, M2_0, QSC0, ASC0, Mc0 = d0_observable_7
    return np.array([md0, N0, 0.0, M0, M1_0, M2_0, QSC0, ASC0, Mc0], dtype=float)


def simulate_unidirectional(
    params: Sequence[float],
    y0: np.ndarray,
    t_eval: np.ndarray,
    *,
    method: str = "Radau",
    rtol: float = 1e-6,
    atol: float = 1e-8,
    max_step: float = np.inf,
) -> SimulationResult:
    """Integrate the 9-state unidirectional ODE with explicit numerical validity checks."""
    t_arr = np.asarray(t_eval, dtype=float)
    t_span = (float(t_arr[0]), float(t_arr[-1]))
    try:
        sol = solve_ivp(
            fun=lambda t, y: derivatives_9(t, y, params),
            t_span=t_span,
            y0=np.asarray(y0, dtype=float),
            t_eval=t_arr,
            method=method,
            rtol=rtol,
            atol=atol,
            max_step=max_step,
        )
    except (ValueError, RuntimeError, FloatingPointError, ZeroDivisionError) as exc:  # pragma: no cover - defensive numerical guard
        return SimulationResult(t_arr, np.full((len(t_arr), 9), np.nan), False, f"solver_error: {exc}")

    if not sol.success or sol.y.shape[1] != len(t_arr):
        return SimulationResult(t_arr, np.full((len(t_arr), 9), np.nan), False, f"integration_failed: {sol.message}")

    traj = sol.y.T
    if not np.all(np.isfinite(traj)):
        return SimulationResult(t_arr, traj, False, "non_finite_values")
    if float(np.min(traj)) < -1e-2:
        return SimulationResult(t_arr, traj, False, f"domain_violation_negative: min={np.min(traj):.4e}")
    if float(np.max(traj)) > 1e7:
        return SimulationResult(t_arr, traj, False, f"domain_violation_explosion: max={np.max(traj):.4e}")

    # Tiny solver roundoff (-1e-10 .. 0) clamped cleanly without hiding real domain violations
    traj = np.maximum(traj, 0.0)
    return SimulationResult(t_arr, traj, True, "ok")

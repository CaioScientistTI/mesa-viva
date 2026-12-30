"""Mesa Viva v1.0 — 12-State Bidirectional Multiscale Niche ODE Model.

Directly tests Caio's central scientific hypothesis on real longitudinal scRNA-seq
data (McKellar et al., 2021 training; De Micheli et al., 2020 blind external test):
does extending immune-myogenic dynamics with stromal ECM progenitors (FAP_stem,
FAP_remod), vascular endothelial cells (EC), homeostatic equilibrium, and
bidirectional niche feedback improve tissue-level predictability?

State vector (length 12):
    0: Md        (latent_unobserved) — damaged/necrotic myonuclei
    1: N         (observed/derived)  — neutrophils
    2: Nd        (latent_unobserved) — apoptotic neutrophils
    3: M         (observed/derived)  — monocytes
    4: M1        (observed/derived)  — pro-inflammatory macrophages
    5: M2        (observed/derived)  — restorative/anti-inflammatory macrophages
    6: QSC       (observed/derived)  — quiescent muscle satellite cells
    7: ASC       (observed/derived)  — activated/proliferating satellite cells
    8: Mc        (observed/derived)  — differentiating myocytes
    9: FAP_stem  (observed/derived)  — quiescent/stem fibro-adipogenic progenitors
   10: FAP_remod (observed/derived)  — activated pro-remodeling/ECM FAPs
   11: EC        (observed/derived)  — vascular endothelial cells

Mathematical guarantees:
1. Exact healthy homeostatic fixed point: when Md = 0 and y = y_basal, dy/dt = 0
   identically (verified to < 1e-10 over 28 days in automated invariant tests).
2. Explicit ablation mode (`bidirectional=False`) sets cross-compartment feedback
   couplings (FAP->Monocyte, FAP->ASC, EC->Mc, Myogenic->EC) to zero so the
   contribution of bidirectional niche networks is tested objectively without bias.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from mesa_viva.models.ode_unidirectional import SimulationResult

STATE_NAMES_12 = [
    "Md",
    "N",
    "Nd",
    "M",
    "M1",
    "M2",
    "QSC",
    "ASC",
    "Mc",
    "FAP_stem",
    "FAP_remod",
    "EC",
]
OBSERVABLE_INDICES_12 = [1, 3, 4, 5, 6, 7, 8, 9, 10, 11]
OBSERVABLE_NAMES_12 = [STATE_NAMES_12[i] for i in OBSERVABLE_INDICES_12]
SHARED_7_INDICES_IN_12 = [1, 3, 4, 5, 6, 7, 8]
NICHE_3_INDICES_IN_12 = [9, 10, 11]

# Fixed physiological carrying-capacity / saturation anchors (cells/mm3)
# Declared explicitly as model structural constants (not estimated biological constants).
K_NICHE_SAT = 3000.0
K_FAP_STEM_CAP = 3500.0
K_FAP_REMOD_CAP = 14000.0
K_EC_CAP = 14000.0

PARAM_NAMES_27 = [
    # Core damage + immune (0..10)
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
    # Myogenic core (11..16)
    "cQSCN",
    "cQSCMd",
    "cASCM2",
    "cASCpro",
    "cASCdiff",
    "cMcout",
    # Bidirectional niche couplings & stromal/vascular kinetics (17..26)
    "cMFAP",      # 17: FAP_remod (Ccl7/Cxcl1/Cxcl5) -> Monocyte recruitment (De Micheli 2020)
    "wFAPmyo",    # 18: FAP_remod (Midkine/IL-6/ECM) -> ASC proliferation boost (McKellar 2021)
    "wECmyo",     # 19: EC (Apelin/OSM/Postn) -> ASC->Mc differentiation boost (Latroche 2017)
    "cFAPact",    # 20: Injury (Md) activates FAP_stem -> FAP_remod
    "cFAPclr",    # 21: M1 (TNF-a) clears/suppresses FAP_remod (Loomis 2023)
    "cFAPpro",    # 22: M2 (TGF-b) drives logistic expansion of FAP_remod
    "cFAPren",    # 23: M2-assisted restoration FAP_remod -> FAP_stem niche pool
    "cECdmg",     # 24: Acute toxin/damage microvascular loss of EC
    "cECangM2",   # 25: M2 (VEGF/OSM) angiogenic recovery of EC
    "cECangMyo",  # 26: Bidirectional Myogenic (ASC+Mc, Apelin/Postn) -> EC angiogenesis
]

BIDIRECTIONAL_INDICES = [17, 18, 19, 26]

PARAMS_INIT_27 = np.array(
    [
        # 0..16 initialized near Al-Ghazawi order-of-magnitude / calibrated range
        2.0e-05,
        3.5e-04,
        9.0e-02,
        1.3e+00,
        2.2e-04,
        2.0e+01,
        9.0e-05,
        3.0e+00,
        3.8e+02,
        1.0e+03,
        5.0e-02,
        6.0e-04,
        5.0e-06,
        2.5e-04,
        2.0e-04,
        6.0e-05,
        5.0e-01,
        # 17..26 stromal, vascular & bidirectional couplings
        2.5e-02,  # cMFAP
        4.0e-01,  # wFAPmyo (dimensionless bounded Hill weight)
        3.5e-01,  # wECmyo  (dimensionless bounded Hill weight)
        1.5e-04,  # cFAPact
        8.0e-05,  # cFAPclr
        8.0e-05,  # cFAPpro
        1.5e-05,  # cFAPren
        6.0e-05,  # cECdmg
        6.0e-05,  # cECangM2
        1.5e-04,  # cECangMyo
    ],
    dtype=float,
)


def param_bounds_27(*, bidirectional: bool = True) -> list[tuple[float, float]]:
    bounds: list[tuple[float, float]] = []
    for i, p in enumerate(PARAMS_INIT_27):
        if not bidirectional and i in BIDIRECTIONAL_INDICES:
            bounds.append((0.0, 0.0))
        elif i in (18, 19):  # dimensionless Hill coupling weights bounded in [0, 3]
            bounds.append((0.0, 3.0))
        elif i == 17:  # cMFAP
            bounds.append((0.0, 2.0))
        elif i == 26:  # cECangMyo
            bounds.append((0.0, 5e-3))
        else:
            bounds.append((float(p * 0.01), float(p * 100.0)))
    return bounds


@dataclass(frozen=True)
class BasalHomeostasis12:
    """Day-0 uninjured resident cell abundances anchoring the exact healthy fixed point."""

    N0: float
    M0: float
    M2_0: float
    QSC0: float
    FAP_stem0: float
    FAP_remod0: float
    EC0: float

    def healthy_state_vector(self) -> np.ndarray:
        return np.array(
            [
                0.0,
                self.N0,
                0.0,
                self.M0,
                0.0,
                self.M2_0,
                self.QSC0,
                0.0,
                0.0,
                self.FAP_stem0,
                self.FAP_remod0,
                self.EC0,
            ],
            dtype=float,
        )

    def injured_state_vector(self, d0_obs_10: Sequence[float], md0: float = 30000.0) -> np.ndarray:
        N0, M0, M1_0, M2_0, QSC0, ASC0, Mc0, FAPs0, FAPr0, EC0 = d0_obs_10
        return np.array(
            [md0, N0, 0.0, M0, M1_0, M2_0, QSC0, ASC0, Mc0, FAPs0, FAPr0, EC0],
            dtype=float,
        )


def basal_from_d0(d0_obs_10: Sequence[float]) -> BasalHomeostasis12:
    N0, M0, _M1, M2_0, QSC0, _ASC, _Mc, FAPs0, FAPr0, EC0 = d0_obs_10
    return BasalHomeostasis12(
        N0=float(N0),
        M0=float(M0),
        M2_0=float(M2_0),
        QSC0=float(QSC0),
        FAP_stem0=float(FAPs0),
        FAP_remod0=float(FAPr0),
        EC0=float(EC0),
    )


def derivatives_12(
    t: float,
    y: np.ndarray,
    params: Sequence[float],
    basal: BasalHomeostasis12,
) -> list[float]:
    """Right-hand side of the 12-state bidirectional multiscale niche ODE."""
    _ = t
    Md, N, Nd, M, M1, M2, QSC, ASC, Mc, FAPs, FAPr, EC = y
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
        cMFAP,
        wFAPmyo,
        wECmyo,
        cFAPact,
        cFAPclr,
        cFAPpro,
        cFAPren,
        cECdmg,
        cECangM2,
        cECangMyo,
    ) = params

    # Excess above basal healthy homeostasis (zero at healthy fixed point)
    eN = max(N - basal.N0, 0.0)
    eM2 = max(M2 - basal.M2_0, 0.0)
    eFAPr = max(FAPr - basal.FAP_remod0, 0.0)

    debris = max(Md, 0.0) + max(Nd, 0.0)
    m1_to_m2 = (cM1M2 / (cM2inhib + debris)) * M1

    # Bounded saturating niche modulation factors (>= 1.0)
    phi_fap_myo = 1.0 + wFAPmyo * (eFAPr / (K_NICHE_SAT + eFAPr))
    ec_denom = max(basal.EC0, 1.0) + max(EC, 0.0)
    phi_ec_diff = 1.0 + wECmyo * (max(EC, 0.0) / ec_denom)

    # 1. Damage & neutrophil clearance
    dMd = -cNMd * N * Md - cM1Md * M1 * Md
    dN = cNin * Md - cNout * (N - basal.N0) - cNMd * N * Md
    dNd = cNMd * N * Md - cM1Nd * M1 * Nd

    # 2. Monocyte & macrophage axis WITH bidirectional FAP chemokine recruitment (Ccl7/Cxcl1/5)
    dM = cMin * eN + cMFAP * eFAPr - cMM1 * M * debris - cMout * (M - basal.M0)
    dM1 = cMM1 * M * debris - m1_to_m2
    dM2 = m1_to_m2 - cM2out * (M2 - basal.M2_0)

    # 3. Myogenic lineage WITH FAP (Midkine/ECM) & EC (Apelin/OSM/Postn) niche couplings
    act_flux = (cQSCN * eN + cQSCMd * Md) * QSC
    ren_flux = cASCM2 * M2 * ASC
    pro_flux = cASCpro * M1 * ASC * phi_fap_myo
    diff_flux = cASCdiff * M2 * ASC * phi_ec_diff

    dQSC = -act_flux + ren_flux
    dASC = act_flux + pro_flux - ren_flux - diff_flux
    dMc = diff_flux - cMcout * Mc

    # 4. Stromal ECM axis: FAP_stem <-> FAP_remod regulated by injury, M1 (TNF-a), and M2 (TGF-b)
    fap_act_flux = cFAPact * FAPs * Md
    fap_ren_flux = cFAPren * eM2 * FAPr * max(1.0 - FAPs / K_FAP_STEM_CAP, 0.0)
    fap_pro_flux = cFAPpro * eM2 * FAPr * max(1.0 - FAPr / K_FAP_REMOD_CAP, 0.0)
    fap_clr_flux = cFAPclr * M1 * FAPr

    dFAPs = -fap_act_flux + fap_ren_flux
    dFAPr = fap_act_flux - fap_clr_flux + fap_pro_flux - fap_ren_flux

    # 5. Vascular endothelial axis WITH bidirectional myo-angiogenic coupling (M2 + ASC + Mc -> EC)
    ec_loss = cECdmg * EC * Md
    ec_gain = (cECangM2 * eM2 + cECangMyo * (ASC + Mc)) * EC * max(1.0 - EC / K_EC_CAP, 0.0)
    dEC = -ec_loss + ec_gain

    return [dMd, dN, dNd, dM, dM1, dM2, dQSC, dASC, dMc, dFAPs, dFAPr, dEC]


def simulate_multiscale_niche(
    params: Sequence[float],
    y0: np.ndarray,
    basal: BasalHomeostasis12,
    t_eval: np.ndarray,
    *,
    method: str = "Radau",
    rtol: float = 1e-6,
    atol: float = 1e-8,
    max_step: float = np.inf,
) -> SimulationResult:
    """Integrate the 12-state bidirectional niche ODE with explicit numerical checks."""
    t_arr = np.asarray(t_eval, dtype=float)
    t_span = (float(t_arr[0]), float(t_arr[-1]))
    try:
        sol = solve_ivp(
            fun=lambda t, y: derivatives_12(t, y, params, basal),
            t_span=t_span,
            y0=np.asarray(y0, dtype=float),
            t_eval=t_arr,
            method=method,
            rtol=rtol,
            atol=atol,
            max_step=max_step,
        )
    except (ValueError, RuntimeError, FloatingPointError, ZeroDivisionError) as exc:  # pragma: no cover - defensive numerical guard
        return SimulationResult(
            t_arr, np.full((len(t_arr), 12), np.nan), False, f"solver_error: {exc}"
        )

    if not sol.success or sol.y.shape[1] != len(t_arr):
        return SimulationResult(
            t_arr, np.full((len(t_arr), 12), np.nan), False, f"integration_failed: {sol.message}"
        )

    traj = sol.y.T
    if not np.all(np.isfinite(traj)):
        return SimulationResult(t_arr, traj, False, "non_finite_values")
    if float(np.min(traj)) < -1e-2:
        return SimulationResult(
            t_arr, traj, False, f"domain_violation_negative: min={np.min(traj):.4e}"
        )
    if float(np.max(traj)) > 1e7:
        return SimulationResult(
            t_arr, traj, False, f"domain_violation_explosion: max={np.max(traj):.4e}"
        )

    traj = np.maximum(traj, 0.0)
    return SimulationResult(t_arr, traj, True, "ok")

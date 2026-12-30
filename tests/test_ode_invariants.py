"""Mathematical & physical invariant tests for the 9-state unidirectional ODE
and Mesa Viva 12-state bidirectional multiscale niche ODE.
"""

from __future__ import annotations

import numpy as np

from mesa_viva.models.ode_multiscale_niche import (
    BIDIRECTIONAL_INDICES,
    PARAMS_INIT_27,
    BasalHomeostasis12,
    derivatives_12,
    param_bounds_27,
    simulate_multiscale_niche,
)
from mesa_viva.models.ode_unidirectional import (
    PARAMS_PUBLISHED_AL_GHAZAWI_2025,
    build_initial_state_9,
    simulate_unidirectional,
)


def _sample_d0_10() -> np.ndarray:
    return np.array([18.0, 43.0, 0.0, 57.0, 108.0, 0.0, 0.0, 1100.0, 900.0, 4500.0], dtype=float)


def test_mesa_viva_12state_exact_healthy_homeostasis_invariant() -> None:
    """When Md = 0 (no injury) and y = y_basal, dy/dt MUST be identically zero
    and 28-day drift must stay < 1e-10 cells/mm3.
    """
    d0 = _sample_d0_10()
    basal = BasalHomeostasis12(
        N0=d0[0], M0=d0[1], M2_0=d0[3], QSC0=d0[4], FAP_stem0=d0[7], FAP_remod0=d0[8], EC0=d0[9]
    )
    y_healthy = basal.healthy_state_vector()

    rhs = np.asarray(derivatives_12(0.0, y_healthy, PARAMS_INIT_27, basal), dtype=float)
    assert float(np.max(np.abs(rhs))) == 0.0

    t_28 = np.linspace(0.0, 28.0, 57)
    sim = simulate_multiscale_niche(PARAMS_INIT_27, y_healthy, basal, t_28, method="Radau")
    assert sim.valid is True
    drift = float(np.max(np.abs(sim.states - y_healthy[None, :])))
    assert drift < 1e-10


def test_al_ghazawi_9state_violates_healthy_homeostasis() -> None:
    """Documented structural audit finding: at Md=0, Al-Ghazawi's 9-state ODE decays
    resident N, M, and M2 cells toward zero.
    """
    d0_7 = _sample_d0_10()[:7]
    y0_healthy_9 = build_initial_state_9(d0_7, md0=0.0)
    t_28 = np.linspace(0.0, 28.0, 57)
    sim = simulate_unidirectional(PARAMS_PUBLISHED_AL_GHAZAWI_2025, y0_healthy_9, t_28, method="Radau")
    assert sim.valid is True
    # Resident M2 decays substantially over 28 days (> 10 cells/mm3 loss)
    assert sim.states[-1, 5] < y0_healthy_9[5] - 10.0


def test_integrator_step_convergence_and_non_negativity() -> None:
    d0 = _sample_d0_10()
    basal = BasalHomeostasis12(
        N0=d0[0], M0=d0[1], M2_0=d0[3], QSC0=d0[4], FAP_stem0=d0[7], FAP_remod0=d0[8], EC0=d0[9]
    )
    y0 = basal.injured_state_vector(d0)
    t_grid = np.linspace(0.0, 7.0, 71)

    sim_coarse = simulate_multiscale_niche(
        PARAMS_INIT_27, y0, basal, t_grid, method="Radau", rtol=1e-6, atol=1e-8
    )
    sim_fine = simulate_multiscale_niche(
        PARAMS_INIT_27, y0, basal, t_grid, method="Radau", rtol=1e-9, atol=1e-11
    )
    assert sim_coarse.valid and sim_fine.valid
    assert float(np.min(sim_coarse.states)) >= 0.0
    assert float(np.min(sim_fine.states)) >= 0.0

    max_rel = float(
        np.max(np.abs(sim_coarse.states - sim_fine.states) / np.maximum(np.abs(sim_fine.states), 1.0))
    )
    assert max_rel < 1e-3


def test_ablation_bounds_zero_bidirectional_couplings() -> None:
    bounds_abl = param_bounds_27(bidirectional=False)
    bounds_full = param_bounds_27(bidirectional=True)

    for idx in BIDIRECTIONAL_INDICES:
        assert bounds_abl[idx] == (0.0, 0.0)
        assert bounds_full[idx][1] > 0.0


def test_deterministic_reproducibility_and_explosion_guard() -> None:
    d0 = _sample_d0_10()
    basal = BasalHomeostasis12(
        N0=d0[0], M0=d0[1], M2_0=d0[3], QSC0=d0[4], FAP_stem0=d0[7], FAP_remod0=d0[8], EC0=d0[9]
    )
    y0 = basal.injured_state_vector(d0)
    t_grid = np.array([0.0, 1.0, 2.0, 3.5, 5.0, 7.0])

    s1 = simulate_multiscale_niche(PARAMS_INIT_27, y0, basal, t_grid, method="Radau")
    s2 = simulate_multiscale_niche(PARAMS_INIT_27, y0, basal, t_grid, method="Radau")
    assert np.array_equal(s1.states, s2.states)

    # Pathological explosive proliferation rate must be rejected rather than silently accepted
    bad_params = PARAMS_INIT_27.copy()
    bad_params[14] = 1e2  # explosive cASCpro
    s_bad = simulate_multiscale_niche(bad_params, y0, basal, t_grid, method="Radau")
    assert s_bad.valid is False

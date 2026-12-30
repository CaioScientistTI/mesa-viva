"""End-to-end reproducible scientific experiment pipeline for Mesa Viva v1.0.

Zero-leakage protocol:
- Training & bootstrap calibration use ONLY McKellar (Sheet A, 21 replicates, 89,382 cells).
- External validation uses De Micheli (Sheet B, 14 replicates, 65,234 cells), evaluated both
  on ALL replicates (n=14) and on NON-FACS whole-muscle replicates (n=9, removing Calcein
  sorting bias documented in De Micheli et al. 2020 Fig. S2).
- Every model is compared against non-mechanistic baselines (Null D0, Log-Quadratic Trend,
  Empirical Interpolation) in BOTH Martinez-calibrated absolute space (derived) and
  scale-free compositional proportion space (observed).
"""

from __future__ import annotations

import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from mesa_viva import __version__
from mesa_viva.data.ingestion import (
    STATES_7,
    STATES_10,
    aggregate_replicates,
    load_raw_datasets,
    pivot_matrix,
    summarize_and_calibrate,
)
from mesa_viva.data.registry import export_ontology_payload
from mesa_viva.models.baselines import (
    predict_empirical_interp,
    predict_log_quadratic_trend,
)
from mesa_viva.models.ode_multiscale_niche import (
    NICHE_3_INDICES_IN_12,
    OBSERVABLE_INDICES_12,
    PARAM_NAMES_27,
    SHARED_7_INDICES_IN_12,
    BasalHomeostasis12,
    basal_from_d0,
    simulate_multiscale_niche,
)
from mesa_viva.models.ode_unidirectional import (
    OBSERVABLE_INDICES_9,
    PARAMS_PUBLISHED_AL_GHAZAWI_2025,
    build_initial_state_9,
    simulate_unidirectional,
)
from mesa_viva.validation.calibration import (
    FitResult,
    fit_multiscale_niche_12,
    fit_unidirectional_9,
)
from mesa_viva.validation.metrics import (
    baseline_skill_score,
    compute_evaluation_metrics,
    to_simplex,
)
from mesa_viva.validation.sensitivity import run_prcc_analysis


def _ensemble_trajectories_9(
    boot_params: np.ndarray,
    y0: np.ndarray,
    t_eval: np.ndarray,
) -> dict[str, np.ndarray]:
    trajs = []
    for p in boot_params:
        sim = simulate_unidirectional(p, y0, t_eval, method="Radau")
        if sim.valid:
            trajs.append(sim.states[:, OBSERVABLE_INDICES_9])
    arr = np.stack(trajs, axis=0)
    return {
        "p05": np.percentile(arr, 5, axis=0),
        "p25": np.percentile(arr, 25, axis=0),
        "p50": np.percentile(arr, 50, axis=0),
        "p75": np.percentile(arr, 75, axis=0),
        "p95": np.percentile(arr, 95, axis=0),
    }


def _ensemble_trajectories_12(
    boot_params: np.ndarray,
    y0: np.ndarray,
    basal: BasalHomeostasis12,
    t_eval: np.ndarray,
    obs_indices: list[int] = OBSERVABLE_INDICES_12,
) -> dict[str, np.ndarray]:
    trajs = []
    for p in boot_params:
        sim = simulate_multiscale_niche(p, y0, basal, t_eval, method="Radau")
        if sim.valid:
            trajs.append(sim.states[:, obs_indices])
    arr = np.stack(trajs, axis=0)
    return {
        "p05": np.percentile(arr, 5, axis=0),
        "p25": np.percentile(arr, 25, axis=0),
        "p50": np.percentile(arr, 50, axis=0),
        "p75": np.percentile(arr, 75, axis=0),
        "p95": np.percentile(arr, 95, axis=0),
    }


def run_full_experiment(
    raw_xlsx_path: Path,
    *,
    n_boot: int = 24,
    n_prcc: int = 180,
    seed: int = 20261230,
) -> dict[str, Any]:
    """Execute full reproducible audit, calibration, ablation, retrospective external evaluation, and PRCC."""
    t_start = time.perf_counter()

    # 1. Audited raw ingestion
    mck_raw, dem_raw, audit = load_raw_datasets(
        raw_xlsx_path, verify_checksum=True, fix_mom_monocytes_typo=True
    )

    # 7-state tables (apples-to-apples with Al-Ghazawi 2025)
    mck_rep_7 = aggregate_replicates(mck_raw, STATES_7, subset="all")
    dem_all_rep_7 = aggregate_replicates(dem_raw, STATES_7, subset="all")
    dem_nofacs_rep_7 = aggregate_replicates(dem_raw, STATES_7, subset="non_facs")

    mck_sum_7 = summarize_and_calibrate(mck_rep_7)
    dem_all_sum_7 = summarize_and_calibrate(dem_all_rep_7)
    dem_nofacs_sum_7 = summarize_and_calibrate(dem_nofacs_rep_7)

    # 10-state tables (including FAP_stem, FAP_remod, EC)
    mck_rep_10 = aggregate_replicates(mck_raw, STATES_10, subset="all")
    dem_all_rep_10 = aggregate_replicates(dem_raw, STATES_10, subset="all")
    dem_nofacs_rep_10 = aggregate_replicates(dem_raw, STATES_10, subset="non_facs")

    mck_sum_10 = summarize_and_calibrate(mck_rep_10)
    dem_all_sum_10 = summarize_and_calibrate(dem_all_rep_10)
    dem_nofacs_sum_10 = summarize_and_calibrate(dem_nofacs_rep_10)

    # Training matrices
    mck_days_7, mck_mat_7 = pivot_matrix(mck_sum_7, STATES_7, "target_mean")
    mck_days_10, mck_mat_10 = pivot_matrix(mck_sum_10, STATES_10, "target_mean")

    # Validation matrices
    dem_all_days_7, dem_all_mat_7 = pivot_matrix(dem_all_sum_7, STATES_7, "target_mean")
    dem_nf_days_7, dem_nf_mat_7 = pivot_matrix(dem_nofacs_sum_7, STATES_7, "target_mean")
    dem_all_days_10, dem_all_mat_10 = pivot_matrix(dem_all_sum_10, STATES_10, "target_mean")
    dem_nf_days_10, dem_nf_mat_10 = pivot_matrix(dem_nofacs_sum_10, STATES_10, "target_mean")

    # 2. Calibration strictly on McKellar
    fit_uni: FitResult = fit_unidirectional_9(mck_rep_7, n_boot=n_boot, seed=seed)
    fit_multi_ablation: FitResult = fit_multiscale_niche_12(
        mck_rep_10,
        bidirectional=False,
        n_boot=n_boot,
        seed=seed + 1,
        warm_start_core_17=fit_uni.best_params,
    )
    fit_multi_bidir: FitResult = fit_multiscale_niche_12(
        mck_rep_10,
        bidirectional=True,
        n_boot=n_boot,
        seed=seed + 2,
        warm_start_core_17=fit_multi_ablation.best_params[:17],
    )

    # 3. Structural invariants audit (Healthy Fixed-Point over 28 days + Step Convergence)
    mck_basal_12 = basal_from_d0(mck_mat_10[0])
    t_28 = np.linspace(0.0, 28.0, 57)
    healthy_9 = simulate_unidirectional(
        PARAMS_PUBLISHED_AL_GHAZAWI_2025,
        build_initial_state_9(mck_mat_7[0], md0=0.0),
        t_28,
        method="Radau",
    )
    healthy_12 = simulate_multiscale_niche(
        fit_multi_bidir.best_params,
        mck_basal_12.healthy_state_vector(),
        mck_basal_12,
        t_28,
        method="Radau",
    )
    drift_healthy_9 = float(np.max(np.abs(healthy_9.states[-1] - healthy_9.states[0])))
    drift_healthy_12 = float(np.max(np.abs(healthy_12.states[-1] - healthy_12.states[0])))

    # Step convergence check (rtol 1e-6 vs 1e-9) on injured 0-7d trajectory
    t_grid = np.linspace(0.0, 7.0, 71)
    y0_mck_12 = mck_basal_12.injured_state_vector(mck_mat_10[0])
    sim_coarse = simulate_multiscale_niche(
        fit_multi_bidir.best_params, y0_mck_12, mck_basal_12, t_grid, method="Radau", rtol=1e-6, atol=1e-8
    )
    sim_fine = simulate_multiscale_niche(
        fit_multi_bidir.best_params, y0_mck_12, mck_basal_12, t_grid, method="Radau", rtol=1e-9, atol=1e-11
    )
    max_conv_rel_diff = float(
        np.max(np.abs(sim_coarse.states - sim_fine.states) / np.maximum(np.abs(sim_fine.states), 1.0))
    )

    invariants = {
        "al_ghazawi_9state_healthy_28d_max_drift_cells_mm3": drift_healthy_9,
        "al_ghazawi_9state_preserves_homeostasis": drift_healthy_9 < 1e-6,
        "mesa_viva_12state_healthy_28d_max_drift_cells_mm3": drift_healthy_12,
        "mesa_viva_12state_preserves_homeostasis": drift_healthy_12 < 1e-10,
        "integrator_convergence_max_rel_diff_1e6_vs_1e9": max_conv_rel_diff,
        "integrator_converged": max_conv_rel_diff < 1e-3,
    }

    # 4. Retrospective external evaluation suite (post-injury days t > 0)
    validation_records: list[dict[str, Any]] = []

    def eval_and_record(
        split_name: str,
        regime: str,
        benchmark_space: str,
        model_id: str,
        y_true_post: np.ndarray,
        y_pred_post: np.ndarray,
        state_names: list[str],
        scale_denoms: np.ndarray,
        lo_90: np.ndarray | None = None,
        hi_90: np.ndarray | None = None,
    ) -> dict[str, Any]:
        metrics = compute_evaluation_metrics(
            y_true_post,
            y_pred_post,
            state_names,
            scale_denominators=scale_denoms,
            lower_90=lo_90,
            upper_90=hi_90,
        )
        rec = {
            "split": split_name,
            "regime": regime,
            "benchmark_space": benchmark_space,
            "model_id": model_id,
            **metrics,
        }
        validation_records.append(rec)
        return rec

    # Denominators from McKellar post-injury max (strictly training-derived scale)
    scales_7 = np.maximum(np.max(mck_mat_7[1:], axis=0), 1.0)
    scales_10 = np.maximum(np.max(mck_mat_10[1:], axis=0), 1.0)
    scales_niche3 = scales_10[7:10]

    splits_7 = [
        ("train_mckellar", "train_in_sample", mck_days_7, mck_mat_7, mck_mat_7[0]),
        ("blind_demicheli_all", "zero_target_transport", dem_all_days_7, dem_all_mat_7, mck_mat_7[0]),
        ("blind_demicheli_all", "d0_baseline_conditioned", dem_all_days_7, dem_all_mat_7, dem_all_mat_7[0]),
        ("blind_demicheli_non_facs", "zero_target_transport", dem_nf_days_7, dem_nf_mat_7, mck_mat_7[0]),
        ("blind_demicheli_non_facs", "d0_baseline_conditioned", dem_nf_days_7, dem_nf_mat_7, dem_nf_mat_7[0]),
    ]

    for split_name, regime, eval_days, eval_mat, init_d0_7 in splits_7:
        post_t = eval_days[1:]
        post_y = eval_mat[1:]

        # Baselines (only evaluated once per split under zero_target_transport / train_in_sample,
        # and null_d0 also reflects init_d0_7)
        null_pred = np.tile(init_d0_7, (len(post_t), 1))
        interp_pred = predict_empirical_interp(mck_days_7, mck_mat_7, post_t)
        logq_pred = predict_log_quadratic_trend(mck_days_7, mck_mat_7, post_t)

        eval_and_record(split_name, regime, "shared_7_immune_myogenic", "null_d0_constant", post_y, null_pred, STATES_7, scales_7)
        eval_and_record(split_name, regime, "shared_7_immune_myogenic", "log_quadratic_trend", post_y, logq_pred, STATES_7, scales_7)
        eval_and_record(split_name, regime, "shared_7_immune_myogenic", "empirical_train_interp", post_y, interp_pred, STATES_7, scales_7)

        # Al-Ghazawi published 9-state
        y0_9 = build_initial_state_9(init_d0_7)
        sim_pub = simulate_unidirectional(PARAMS_PUBLISHED_AL_GHAZAWI_2025, y0_9, eval_days, method="Radau")
        eval_and_record(
            split_name,
            regime,
            "shared_7_immune_myogenic",
            "ode_unidirectional_published",
            post_y,
            sim_pub.states[1:, OBSERVABLE_INDICES_9],
            STATES_7,
            scales_7,
        )

        # Unidirectional refit + bootstrap 90%
        sim_uni = simulate_unidirectional(fit_uni.best_params, y0_9, eval_days, method="Radau")
        ens_uni = _ensemble_trajectories_9(fit_uni.bootstrap_params, y0_9, eval_days)
        eval_and_record(
            split_name,
            regime,
            "shared_7_immune_myogenic",
            "ode_unidirectional_refit",
            post_y,
            sim_uni.states[1:, OBSERVABLE_INDICES_9],
            STATES_7,
            scales_7,
            lo_90=ens_uni["p05"][1:],
            hi_90=ens_uni["p95"][1:],
        )

    # 10-state & shared-7 & niche-3 evaluations for the 12-state ODEs + baselines
    splits_10 = [
        ("train_mckellar", "train_in_sample", mck_days_10, mck_mat_10, mck_mat_10[0]),
        ("blind_demicheli_all", "zero_target_transport", dem_all_days_10, dem_all_mat_10, mck_mat_10[0]),
        ("blind_demicheli_all", "d0_baseline_conditioned", dem_all_days_10, dem_all_mat_10, dem_all_mat_10[0]),
        ("blind_demicheli_non_facs", "zero_target_transport", dem_nf_days_10, dem_nf_mat_10, mck_mat_10[0]),
        ("blind_demicheli_non_facs", "d0_baseline_conditioned", dem_nf_days_10, dem_nf_mat_10, dem_nf_mat_10[0]),
    ]

    for split_name, regime, eval_days, eval_mat, init_d0_10 in splits_10:
        post_t = eval_days[1:]
        post_y10 = eval_mat[1:]
        post_y7 = post_y10[:, :7]
        post_yn3 = post_y10[:, 7:10]

        null_10 = np.tile(init_d0_10, (len(post_t), 1))
        interp_10 = predict_empirical_interp(mck_days_10, mck_mat_10, post_t)
        logq_10 = predict_log_quadratic_trend(mck_days_10, mck_mat_10, post_t)

        for b_id, b_pred in [
            ("null_d0_constant", null_10),
            ("log_quadratic_trend", logq_10),
            ("empirical_train_interp", interp_10),
        ]:
            eval_and_record(split_name, regime, "full_10_multiscale_niche", b_id, post_y10, b_pred, STATES_10, scales_10)
            eval_and_record(split_name, regime, "niche_3_fap_endothelial", b_id, post_yn3, b_pred[:, 7:10], STATES_10[7:10], scales_niche3)

        basal_eval = basal_from_d0(init_d0_10)
        y0_12 = basal_eval.injured_state_vector(init_d0_10)

        for fit_obj in (fit_multi_ablation, fit_multi_bidir):
            sim_12 = simulate_multiscale_niche(fit_obj.best_params, y0_12, basal_eval, eval_days, method="Radau")
            ens_12 = _ensemble_trajectories_12(fit_obj.bootstrap_params, y0_12, basal_eval, eval_days, OBSERVABLE_INDICES_12)

            # Full 10-state evaluation
            eval_and_record(
                split_name,
                regime,
                "full_10_multiscale_niche",
                fit_obj.model_id,
                post_y10,
                sim_12.states[1:, OBSERVABLE_INDICES_12],
                STATES_10,
                scales_10,
                lo_90=ens_12["p05"][1:],
                hi_90=ens_12["p95"][1:],
            )
            # Shared 7-state evaluation (note: compared against 10-state-normalized McKellar/DeMicheli targets
            # or 7-state targets; here evaluated consistently on the 7 immune+myogenic states from the 10-state table)
            eval_and_record(
                split_name,
                regime,
                "shared_7_immune_myogenic",
                fit_obj.model_id,
                post_y7,
                sim_12.states[1:, SHARED_7_INDICES_IN_12],
                STATES_7,
                scales_7,
                lo_90=ens_12["p05"][1:, :7],
                hi_90=ens_12["p95"][1:, :7],
            )
            # Newly unlocked 3 niche states (FAP_stem, FAP_remod, EC)
            eval_and_record(
                split_name,
                regime,
                "niche_3_fap_endothelial",
                fit_obj.model_id,
                post_yn3,
                sim_12.states[1:, NICHE_3_INDICES_IN_12],
                STATES_10[7:10],
                scales_niche3,
                lo_90=ens_12["p05"][1:, 7:10],
                hi_90=ens_12["p95"][1:, 7:10],
            )

    # Add baseline skill scores (vs null_d0_constant) to every validation record
    null_lookup = {
        (r["split"], r["regime"], r["benchmark_space"]): r["mean_nmae"]
        for r in validation_records
        if r["model_id"] == "null_d0_constant"
    }
    for r in validation_records:
        key = (r["split"], r["regime"], r["benchmark_space"])
        r["skill_vs_null_nmae"] = baseline_skill_score(r["mean_nmae"], null_lookup[key])

    # 5. Dense continuous trajectories (0-7 days, step 0.1d) for interactive visualization & export
    dense_t = np.round(np.linspace(0.0, 7.0, 71), 4)
    y0_mck_9 = build_initial_state_9(mck_mat_7[0])
    dense_pub_9 = simulate_unidirectional(PARAMS_PUBLISHED_AL_GHAZAWI_2025, y0_mck_9, dense_t, method="Radau")
    dense_uni_9 = simulate_unidirectional(fit_uni.best_params, y0_mck_9, dense_t, method="Radau")
    dense_uni_ens = _ensemble_trajectories_9(fit_uni.bootstrap_params, y0_mck_9, dense_t)

    dense_abl_12 = simulate_multiscale_niche(fit_multi_ablation.best_params, y0_mck_12, mck_basal_12, dense_t, method="Radau")
    dense_abl_ens = _ensemble_trajectories_12(fit_multi_ablation.bootstrap_params, y0_mck_12, mck_basal_12, dense_t)

    dense_bidir_12 = simulate_multiscale_niche(fit_multi_bidir.best_params, y0_mck_12, mck_basal_12, dense_t, method="Radau")
    dense_bidir_ens = _ensemble_trajectories_12(fit_multi_bidir.bootstrap_params, y0_mck_12, mck_basal_12, dense_t)

    # Also compute D0-conditioned trajectory on De Micheli NON-FACS for visual comparison
    dem_nf_basal = basal_from_d0(dem_nf_mat_10[0])
    y0_dem_nf_12 = dem_nf_basal.injured_state_vector(dem_nf_mat_10[0])
    dense_bidir_dem_nf = simulate_multiscale_niche(fit_multi_bidir.best_params, y0_dem_nf_12, dem_nf_basal, dense_t, method="Radau")
    dense_bidir_dem_nf_ens = _ensemble_trajectories_12(fit_multi_bidir.bootstrap_params, y0_dem_nf_12, dem_nf_basal, dense_t)

    # 6. Global PRCC Sensitivity Analysis on Mesa Viva 12-state Bidirectional model
    prcc_result = run_prcc_analysis(
        fit_multi_bidir.best_params,
        y0_mck_12,
        mck_basal_12,
        n_samples=n_prcc,
        perturbation_fraction=0.30,
        seed=seed + 100,
    )

    elapsed_sec = float(time.perf_counter() - t_start)

    return {
        "meta": {
            "mesa_viva_version": __version__,
            "seed": seed,
            "n_boot": n_boot,
            "n_prcc": n_prcc,
            "runtime_seconds": round(elapsed_sec, 3),
            "observed_time_horizon_days": [0.0, 7.0],
            "unobserved_horizon_warning": "Nenhum dado experimental observado está integrado para os dias 8-28, CSA ou fibrose histológica nesta v1.0. O sistema bloqueia alegações de eficácia terapêutica ou extrapolação não validada.",
        },
        "ingestion_audit": asdict(audit),
        "invariants": invariants,
        "ontology": export_ontology_payload(),
        "observed_data": {
            "states_7": STATES_7,
            "states_10": STATES_10,
            "mckellar_replicates_10": mck_rep_10,
            "demicheli_all_replicates_10": dem_all_rep_10,
            "demicheli_non_facs_replicates_10": dem_nofacs_rep_10,
            "mckellar_summary_7": mck_sum_7,
            "demicheli_all_summary_7": dem_all_sum_7,
            "demicheli_non_facs_summary_7": dem_nofacs_sum_7,
            "mckellar_summary_10": mck_sum_10,
            "demicheli_all_summary_10": dem_all_sum_10,
            "demicheli_non_facs_summary_10": dem_nofacs_sum_10,
        },
        "fits": {
            "ode_unidirectional_published": {
                "param_names": fit_uni.param_names,
                "best_params": PARAMS_PUBLISHED_AL_GHAZAWI_2025.tolist(),
            },
            "ode_unidirectional_refit": {
                "param_names": fit_uni.param_names,
                "best_params": fit_uni.best_params.tolist(),
                "train_loss": fit_uni.train_loss,
                "n_boot_valid": fit_uni.n_boot_valid,
                "identifiability": fit_uni.identifiability_table,
            },
            "ode_multiscale_ablation_unidir": {
                "param_names": fit_multi_ablation.param_names,
                "best_params": fit_multi_ablation.best_params.tolist(),
                "train_loss": fit_multi_ablation.train_loss,
                "n_boot_valid": fit_multi_ablation.n_boot_valid,
                "identifiability": fit_multi_ablation.identifiability_table,
            },
            "ode_multiscale_bidirectional": {
                "param_names": PARAM_NAMES_27,
                "best_params": fit_multi_bidir.best_params.tolist(),
                "train_loss": fit_multi_bidir.train_loss,
                "n_boot_valid": fit_multi_bidir.n_boot_valid,
                "identifiability": fit_multi_bidir.identifiability_table,
                "basal_mckellar": asdict(mck_basal_12),
                "basal_demicheli_non_facs": asdict(dem_nf_basal),
            },
        },
        "validation_records": validation_records,
        "trajectories": {
            "days": dense_t.tolist(),
            "ode_unidirectional_published_7": {
                "states": STATES_7,
                "point": dense_pub_9.states[:, OBSERVABLE_INDICES_9].tolist(),
                "proportions": to_simplex(dense_pub_9.states[:, OBSERVABLE_INDICES_9]).tolist(),
                "latent_Md": dense_pub_9.states[:, 0].tolist(),
                "latent_Nd": dense_pub_9.states[:, 2].tolist(),
            },
            "ode_unidirectional_refit_7": {
                "states": STATES_7,
                "point": dense_uni_9.states[:, OBSERVABLE_INDICES_9].tolist(),
                "proportions": to_simplex(dense_uni_9.states[:, OBSERVABLE_INDICES_9]).tolist(),
                "p05": dense_uni_ens["p05"].tolist(),
                "p25": dense_uni_ens["p25"].tolist(),
                "p50": dense_uni_ens["p50"].tolist(),
                "p75": dense_uni_ens["p75"].tolist(),
                "p95": dense_uni_ens["p95"].tolist(),
            },
            "ode_multiscale_ablation_unidir_10": {
                "states": STATES_10,
                "point": dense_abl_12.states[:, OBSERVABLE_INDICES_12].tolist(),
                "proportions": to_simplex(dense_abl_12.states[:, OBSERVABLE_INDICES_12]).tolist(),
                "p05": dense_abl_ens["p05"].tolist(),
                "p25": dense_abl_ens["p25"].tolist(),
                "p50": dense_abl_ens["p50"].tolist(),
                "p75": dense_abl_ens["p75"].tolist(),
                "p95": dense_abl_ens["p95"].tolist(),
            },
            "ode_multiscale_bidirectional_10": {
                "states": STATES_10,
                "point": dense_bidir_12.states[:, OBSERVABLE_INDICES_12].tolist(),
                "proportions": to_simplex(dense_bidir_12.states[:, OBSERVABLE_INDICES_12]).tolist(),
                "p05": dense_bidir_ens["p05"].tolist(),
                "p25": dense_bidir_ens["p25"].tolist(),
                "p50": dense_bidir_ens["p50"].tolist(),
                "p75": dense_bidir_ens["p75"].tolist(),
                "p95": dense_bidir_ens["p95"].tolist(),
                "latent_Md": dense_bidir_12.states[:, 0].tolist(),
                "latent_Nd": dense_bidir_12.states[:, 2].tolist(),
            },
            "ode_multiscale_bidirectional_demicheli_non_facs_d0": {
                "states": STATES_10,
                "point": dense_bidir_dem_nf.states[:, OBSERVABLE_INDICES_12].tolist(),
                "proportions": to_simplex(dense_bidir_dem_nf.states[:, OBSERVABLE_INDICES_12]).tolist(),
                "p05": dense_bidir_dem_nf_ens["p05"].tolist(),
                "p25": dense_bidir_dem_nf_ens["p25"].tolist(),
                "p50": dense_bidir_dem_nf_ens["p50"].tolist(),
                "p75": dense_bidir_dem_nf_ens["p75"].tolist(),
                "p95": dense_bidir_dem_nf_ens["p95"].tolist(),
            },
        },
        "sensitivity_prcc": prcc_result,
    }

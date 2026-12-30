"""Export reproducible star-schema CSV tables (Power BI / audit ready),
immutable run_manifest.json with SHA-256 checksums, data dictionary,
and compact JSON payload for the interactive scientific workbench.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from mesa_viva.data.registry import EpistemicTier


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def export_experiment_bundle(result: dict[str, Any], out_dir: Path) -> dict[str, str]:
    """Write star-schema CSVs, workbench JSON payload, and SHA-256 run_manifest.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    exported_files: dict[str, str] = {}

    # 1. Dimension tables
    dim_dataset = pd.DataFrame(result["ontology"]["verified_datasets"])
    dim_dataset_path = out_dir / "dim_dataset.csv"
    dim_dataset.to_csv(dim_dataset_path, index=False)
    exported_files[dim_dataset_path.name] = _sha256_file(dim_dataset_path)

    dim_layer = pd.DataFrame(result["ontology"]["multiscale_layers"])
    dim_layer_path = out_dir / "dim_biological_layer.csv"
    dim_layer.to_csv(dim_layer_path, index=False)
    exported_files[dim_layer_path.name] = _sha256_file(dim_layer_path)

    dim_edges = pd.DataFrame(result["ontology"]["regulatory_edges"])
    dim_edges_path = out_dir / "dim_regulatory_edges.csv"
    dim_edges.to_csv(dim_edges_path, index=False)
    exported_files[dim_edges_path.name] = _sha256_file(dim_edges_path)

    # 2. Observed biological replicate facts (epistemic_tier = observed)
    obs = result["observed_data"]
    rep_frames = [
        obs["mckellar_replicates_10"].assign(cohort="mckellar_train", epistemic_tier=EpistemicTier.OBSERVED.value),
        obs["demicheli_all_replicates_10"].assign(cohort="demicheli_blind_test", epistemic_tier=EpistemicTier.OBSERVED.value),
    ]
    fact_reps = pd.concat(rep_frames, ignore_index=True)
    fact_reps_path = out_dir / "fact_observed_replicates.csv"
    fact_reps.to_csv(fact_reps_path, index=False)
    exported_files[fact_reps_path.name] = _sha256_file(fact_reps_path)

    # 3. Summarized & Martinez-calibrated facts (proportion = observed, target_mean = derived)
    sum_frames = [
        obs["mckellar_summary_10"].assign(cohort="mckellar_train", subset="all", scale_epistemic_tier=EpistemicTier.DERIVED.value),
        obs["demicheli_all_summary_10"].assign(cohort="demicheli_blind_test", subset="all", scale_epistemic_tier=EpistemicTier.DERIVED.value),
        obs["demicheli_non_facs_summary_10"].assign(cohort="demicheli_blind_test", subset="non_facs", scale_epistemic_tier=EpistemicTier.DERIVED.value),
    ]
    fact_sum = pd.concat(sum_frames, ignore_index=True)
    fact_sum_path = out_dir / "fact_observed_summary.csv"
    fact_sum.to_csv(fact_sum_path, index=False)
    exported_files[fact_sum_path.name] = _sha256_file(fact_sum_path)

    # 4. Validation metrics fact table (epistemic_tier = predicted)
    val_rows = []
    for rec in result["validation_records"]:
        row = {k: v for k, v in rec.items() if k != "per_state"}
        row["epistemic_tier"] = EpistemicTier.PREDICTED.value
        val_rows.append(row)
    fact_val = pd.DataFrame(val_rows)
    fact_val_path = out_dir / "fact_validation_metrics.csv"
    fact_val.to_csv(fact_val_path, index=False)
    exported_files[fact_val_path.name] = _sha256_file(fact_val_path)

    # 5. Per-state validation metrics breakdown
    per_state_rows = []
    for rec in result["validation_records"]:
        for state_name, st_metrics in rec["per_state"].items():
            per_state_rows.append(
                {
                    "split": rec["split"],
                    "regime": rec["regime"],
                    "benchmark_space": rec["benchmark_space"],
                    "model_id": rec["model_id"],
                    "state": state_name,
                    "epistemic_tier": EpistemicTier.PREDICTED.value,
                    **st_metrics,
                }
            )
    fact_val_state = pd.DataFrame(per_state_rows)
    fact_val_state_path = out_dir / "fact_validation_per_state.csv"
    fact_val_state.to_csv(fact_val_state_path, index=False)
    exported_files[fact_val_state_path.name] = _sha256_file(fact_val_state_path)

    # 6. Parameter identifiability fact table (epistemic_tier = inferred)
    ident_rows = []
    for model_id in ("ode_unidirectional_refit", "ode_multiscale_ablation_unidir", "ode_multiscale_bidirectional"):
        for r in result["fits"][model_id]["identifiability"]:
            ident_rows.append(
                {
                    "model_id": model_id,
                    "epistemic_tier": EpistemicTier.INFERRED.value,
                    **r,
                }
            )
    fact_ident = pd.DataFrame(ident_rows)
    fact_ident_path = out_dir / "fact_parameter_identifiability.csv"
    fact_ident.to_csv(fact_ident_path, index=False)
    exported_files[fact_ident_path.name] = _sha256_file(fact_ident_path)

    # 7. Global PRCC sensitivity fact table (epistemic_tier = inferred)
    fact_prcc = pd.DataFrame(result["sensitivity_prcc"]["prcc_records"]).assign(
        epistemic_tier=EpistemicTier.INFERRED.value
    )
    fact_prcc_path = out_dir / "fact_sensitivity_prcc.csv"
    fact_prcc.to_csv(fact_prcc_path, index=False)
    exported_files[fact_prcc_path.name] = _sha256_file(fact_prcc_path)

    # 8. Trajectory quantile facts (epistemic_tier = predicted)
    traj_rows = []
    days = result["trajectories"]["days"]
    for model_key, tdata in result["trajectories"].items():
        if model_key == "days":
            continue
        states = tdata["states"]
        for i, d in enumerate(days):
            for j, st in enumerate(states):
                row = {
                    "model_trajectory_id": model_key,
                    "day": d,
                    "state": st,
                    "point_cells_mm3": tdata["point"][i][j],
                    "proportion": tdata["proportions"][i][j],
                    "p05_cells_mm3": tdata["p05"][i][j] if "p05" in tdata else None,
                    "p25_cells_mm3": tdata["p25"][i][j] if "p25" in tdata else None,
                    "p50_cells_mm3": tdata["p50"][i][j] if "p50" in tdata else None,
                    "p75_cells_mm3": tdata["p75"][i][j] if "p75" in tdata else None,
                    "p95_cells_mm3": tdata["p95"][i][j] if "p95" in tdata else None,
                    "epistemic_tier": EpistemicTier.PREDICTED.value,
                }
                traj_rows.append(row)
    fact_traj = pd.DataFrame(traj_rows)
    fact_traj_path = out_dir / "fact_predictions_trajectory.csv"
    fact_traj.to_csv(fact_traj_path, index=False)
    exported_files[fact_traj_path.name] = _sha256_file(fact_traj_path)

    # 9. Compact JSON workbench payload (serializes DataFrames cleanly)
    workbench_payload = {
        "meta": result["meta"],
        "ingestion_audit": result["ingestion_audit"],
        "invariants": result["invariants"],
        "ontology": result["ontology"],
        "observed_summary": {
            "mckellar_10": obs["mckellar_summary_10"].to_dict(orient="records"),
            "demicheli_all_10": obs["demicheli_all_summary_10"].to_dict(orient="records"),
            "demicheli_non_facs_10": obs["demicheli_non_facs_summary_10"].to_dict(orient="records"),
            "mckellar_replicates_10": obs["mckellar_replicates_10"].to_dict(orient="records"),
            "demicheli_all_replicates_10": obs["demicheli_all_replicates_10"].to_dict(orient="records"),
        },
        "fits": result["fits"],
        "validation_records": result["validation_records"],
        "trajectories": result["trajectories"],
        "sensitivity_prcc": result["sensitivity_prcc"],
    }
    wb_path = out_dir / "mesa_viva_workbench_data.json"
    wb_path.write_text(json.dumps(workbench_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    exported_files[wb_path.name] = _sha256_file(wb_path)

    # 10. Immutable run manifest
    manifest = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "mesa_viva_version": result["meta"]["mesa_viva_version"],
        "seed": result["meta"]["seed"],
        "n_boot": result["meta"]["n_boot"],
        "n_prcc": result["meta"]["n_prcc"],
        "raw_input_sha256": result["ingestion_audit"]["sha256"],
        "raw_input_verified": result["ingestion_audit"]["sha256_verified"],
        "invariants_passed": {
            "mesa_viva_homeostasis_28d": result["invariants"]["mesa_viva_12state_preserves_homeostasis"],
            "integrator_convergence": result["invariants"]["integrator_converged"],
        },
        "epistemic_boundaries": {
            "observed": "Single-cell counts and simplex proportions from McKellar (2021) and De Micheli (2020) via Al-Ghazawi (2025) CC-BY-4.0 S1 Data.",
            "derived": "Absolute abundances (cells/mm3) anchored to Martinez (2010) total monocyte/macrophage flow cytometry (linearly interpolated on D2/D5).",
            "inferred": "Calibrated ODE kinetic rates, bootstrap identifiability CVs, and LHS-PRCC global sensitivities fitted strictly on McKellar.",
            "predicted": "Out-of-sample trajectories and 90% predictive intervals evaluated retrospectively on De Micheli (ALL n=14 and NON-FACS n=9).",
            "hypothesis": "Unmeasured post-D7 trajectories (D8-D28), CSA, histological collagen cross-linking, mechanical stiffness, chromatin ATAC, ncRNA, proteomics, and therapeutic dose/efficacy — explicitly NOT claimed as validated predictions.",
        },
        "artifacts_sha256": exported_files,
    }
    manifest_path = out_dir / "run_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    exported_files[manifest_path.name] = _sha256_file(manifest_path)

    return exported_files

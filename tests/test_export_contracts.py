"""Export contract tests verifying star-schema outputs, epistemic tier labels,
immutable SHA-256 manifest consistency, and ontology integrity.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from mesa_viva.data.registry import EpistemicTier, export_ontology_payload

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
VALID_TIERS = {tier.value for tier in EpistemicTier}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_ontology_has_9_layers_and_valid_epistemic_tiers() -> None:
    ont = export_ontology_payload()
    assert len(ont["multiscale_layers"]) == 9
    assert len(ont["verified_datasets"]) >= 7
    assert len(ont["regulatory_edges"]) >= 12
    for layer in ont["multiscale_layers"]:
        assert layer["epistemic_tier_in_v1"] in VALID_TIERS
    for edge in ont["regulatory_edges"]:
        assert edge["epistemic_tier"] in VALID_TIERS


def test_exported_manifest_and_star_schema_integrity() -> None:
    """Validate processed artifacts produced by `mesa-viva run`."""
    manifest_path = PROCESSED_DIR / "run_manifest.json"
    if not manifest_path.exists():
        # Allows running unit tests cleanly even before a full run on fresh clones
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["raw_input_verified"] is True
    assert manifest["invariants_passed"]["mesa_viva_homeostasis_28d"] is True
    assert manifest["invariants_passed"]["integrator_convergence"] is True

    # Every file listed in run_manifest.json must exist and match SHA-256
    for fname, expected_sha in manifest["artifacts_sha256"].items():
        fpath = PROCESSED_DIR / fname
        assert fpath.exists(), f"Missing exported artifact: {fname}"
        assert _sha256(fpath) == expected_sha, f"Checksum mismatch for {fname}"

    # Verify strict epistemic tier labeling on every exported fact table
    fact_tables = {
        "fact_observed_replicates.csv": "epistemic_tier",
        "fact_observed_summary.csv": "scale_epistemic_tier",
        "fact_validation_metrics.csv": "epistemic_tier",
        "fact_validation_per_state.csv": "epistemic_tier",
        "fact_parameter_identifiability.csv": "epistemic_tier",
        "fact_sensitivity_prcc.csv": "epistemic_tier",
        "fact_predictions_trajectory.csv": "epistemic_tier",
    }
    for fname, tier_col in fact_tables.items():
        df = pd.read_csv(PROCESSED_DIR / fname)
        assert not df.empty, f"Empty table: {fname}"
        assert tier_col in df.columns
        assert set(df[tier_col].unique()).issubset(VALID_TIERS)

    # Workbench JSON must be parseable and carry all sections
    wb = json.loads((PROCESSED_DIR / "mesa_viva_workbench_data.json").read_text(encoding="utf-8"))
    for key in (
        "meta",
        "ingestion_audit",
        "invariants",
        "ontology",
        "observed_summary",
        "fits",
        "validation_records",
        "trajectories",
        "sensitivity_prcc",
    ):
        assert key in wb


def test_web_workbench_contains_epistemic_guardrails() -> None:
    """Ensure the interactive workbench HTML enforces all 5 epistemic tiers and D8-D28 warning."""
    html_path = Path(__file__).resolve().parents[1] / "web" / "index.html"
    assert html_path.exists()
    html = html_path.read_text(encoding="utf-8")
    for required_token in (
        "Observado",
        "Derivado",
        "Inferido",
        "Predito",
        "Hipótese",
        "ZONA NÃO OBSERVADA",
        "MODO HIPÓTESE IN SILICO",
        "MESA_VIVA_EMBEDDED_DATA_START",
    ):
        assert required_token in html, f"Missing guardrail token in web/index.html: {required_token}"


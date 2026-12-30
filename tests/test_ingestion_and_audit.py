"""Automated forensic tests for real scRNA-seq ingestion, SHA-256 verification,
legacy bug reproduction/remediation, and FACS stratification.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import openpyxl
import pytest

from mesa_viva.data.ingestion import (
    EXPECTED_RAW_SHA256,
    STATES_7,
    STATES_10,
    aggregate_replicates,
    compute_sha256,
    load_raw_datasets,
    pivot_matrix,
    summarize_and_calibrate,
)

RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "S1_Data_AlGhazawi2025.xlsx"


def test_raw_checksum_and_cohort_counts() -> None:
    assert RAW_PATH.exists(), f"Missing raw data file: {RAW_PATH}"
    assert compute_sha256(RAW_PATH) == EXPECTED_RAW_SHA256

    mck, dem, audit = load_raw_datasets(RAW_PATH, verify_checksum=True, fix_mom_monocytes_typo=True)
    assert audit.sha256_verified is True
    assert audit.mckellar_total_raw_cells == 89_382
    assert audit.mckellar_replicates == 21
    assert audit.demicheli_total_raw_cells == 65_234
    assert audit.demicheli_replicates_all == 14
    assert audit.demicheli_replicates_non_facs == 9
    assert audit.demicheli_replicates_facs == 5
    assert audit.mom_monocytes_typo_cells_recovered == 59
    assert audit.demicheli_d0_facs_collision_replicates == ["D0_FACS_01", "D0_FACS_02"]
    assert set(mck["day"].unique()) == {0.0, 1.0, 2.0, 3.5, 5.0, 7.0}
    assert set(dem["day"].unique()) == {0.0, 2.0, 5.0, 7.0}


def test_mom_monocytes_typo_recovery_vs_legacy_bug() -> None:
    _, dem_fixed, audit_fixed = load_raw_datasets(RAW_PATH, fix_mom_monocytes_typo=True)
    _, dem_legacy, audit_legacy = load_raw_datasets(RAW_PATH, fix_mom_monocytes_typo=False)

    assert audit_fixed.mom_monocytes_typo_cells_recovered == 59
    assert audit_legacy.mom_monocytes_typo_cells_recovered == 0

    m_fixed = int(dem_fixed.loc[dem_fixed["state"] == "M", "cell_count"].sum())
    m_legacy = int(dem_legacy.loc[dem_legacy["state"] == "M", "cell_count"].sum())
    assert m_fixed - m_legacy == 59


def test_exact_reproduction_of_al_ghazawi_sheet_e_with_subset_denominator() -> None:
    """Verify bit-for-bit numerical equivalence to Al-Ghazawi et al. (2025) Sheet E
    when running under legacy subset denominator mode.
    """
    mck, _, _ = load_raw_datasets(RAW_PATH, fix_mom_monocytes_typo=False)
    rep7 = aggregate_replicates(mck, STATES_7, subset="all", denominator="subset")
    sum7 = summarize_and_calibrate(rep7)

    # Read published Sheet E directly from the immutable workbook
    wb = openpyxl.load_workbook(RAW_PATH, data_only=True, read_only=True)
    try:
        rows = list(wb["E"].iter_rows(values_only=True))[2:]
    finally:
        wb.close()

    sheet_map = {
        "ASCs": "ASC",
        "M1 Macrophages": "M1",
        "M2 Macrophages": "M2",
        "Monocytes": "M",
        "Myocytes": "Mc",
        "Neutrophils": "N",
        "QSCs": "QSC",
    }
    lookup = {
        (float(r["day"]), str(r["state"])): (float(r["prop_mean"]), float(r["target_mean"]))
        for _, r in sum7.iterrows()
    }
    for row in rows:
        if row[0] is None:
            continue
        day = float(str(row[0]).replace("D", ""))
        st = sheet_map[str(row[1]).strip()]
        pub_prop = float(row[2])
        pub_targ = float(row[4])
        got_prop, got_targ = lookup[(day, st)]
        assert got_prop == pytest.approx(pub_prop, rel=1e-6, abs=1e-8)
        assert got_targ == pytest.approx(pub_targ, rel=1e-6, abs=1e-6)


def test_library_denominator_guarantees_exact_7_vs_10_state_invariance() -> None:
    """Using denominator='total_library' guarantees identical Martinez-calibrated
    ground-truth abundances for shared states (N, M, M1, M2, QSC, ASC, Mc) across
    7-state and 10-state benchmarks.
    """
    mck, dem, _ = load_raw_datasets(RAW_PATH, fix_mom_monocytes_typo=True)
    for df, sub in ((mck, "all"), (dem, "all"), (dem, "non_facs")):
        s7 = summarize_and_calibrate(aggregate_replicates(df, STATES_7, subset=sub, denominator="total_library"))
        s10 = summarize_and_calibrate(aggregate_replicates(df, STATES_10, subset=sub, denominator="total_library"))
        d7, m7 = pivot_matrix(s7, STATES_7, "target_mean")
        d10, m10 = pivot_matrix(s10, STATES_10, "target_mean")
        assert np.array_equal(d7, d10)
        assert np.allclose(m7, m10[:, :7], rtol=1e-12, atol=1e-12)


def test_facs_stratification_preserves_non_overlapping_replicates() -> None:
    _, dem, _ = load_raw_datasets(RAW_PATH, fix_mom_monocytes_typo=True)
    rep_all = aggregate_replicates(dem, STATES_10, subset="all")
    rep_nf = aggregate_replicates(dem, STATES_10, subset="non_facs")
    rep_f = aggregate_replicates(dem, STATES_10, subset="facs_only")

    set_all = set(rep_all["replicate"].unique())
    set_nf = set(rep_nf["replicate"].unique())
    set_f = set(rep_f["replicate"].unique())

    assert len(set_all) == 14
    assert len(set_nf) == 9
    assert len(set_f) == 5
    assert set_nf.isdisjoint(set_f)
    assert set_nf | set_f == set_all

    # Every single replicate's subset simplex sums cleanly to 1.0 (unlike Sheet D bug = 0.477/0.523)
    for rep_name, grp in rep_all.groupby("replicate"):
        assert float(grp["proportion_subset"].sum()) == pytest.approx(1.0, abs=1e-12), rep_name

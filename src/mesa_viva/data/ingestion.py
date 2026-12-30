"""Auditable ingestion of real longitudinal scRNA-seq count tables from
Al-Ghazawi et al. (2025, CC-BY 4.0) derived from McKellar et al. (2021)
and De Micheli et al. (2020).

Key scientific safeguards:
1. Verifies SHA-256 checksum of the raw XLSX file before parsing.
2. Fixes and logs the raw-label discrepancy ('Mo/M Monocytes' vs 'M0/M Monocytes',
   59 cells silently dropped in the published S1_Code.py), while optionally allowing
   exact bug reproduction for auditing.
3. Explicitly stratifies De Micheli replicates into ALL (n=14), NON-FACS (n=9),
   and FACS-ONLY (n=5) because De Micheli et al. (2020, Fig. S2) proved Calcein FACS
   depletes MuSCs and anti-inflammatory macrophages.
4. Outputs BOTH pure compositional proportions (observed) AND Martinez (2010)-scaled
   absolute abundances (derived, cells/mm3) so scaling artifacts are transparent.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
import openpyxl
import pandas as pd

EXPECTED_RAW_SHA256 = "e97033572083b2a81005e871c3d7851c6c19286d16cbb95951406cc5dd6b8d62"

# Martinez et al. (2010) total Monocyte + M1 + M2 flow-cytometry anchors (cells/mm3)
# as applied by Al-Ghazawi et al. (2025). D2 and D5 are linearly interpolated.
MARTINEZ_TARGETS_CELLS_PER_MM3: dict[float, float] = {
    0.0: 100.0,
    1.0: 5000.0,
    2.0: 12500.0,
    3.5: 20000.0,
    5.0: 12500.0,
    7.0: 5000.0,
}

STATES_7 = ["N", "M", "M1", "M2", "QSC", "ASC", "Mc"]
STATES_10 = ["N", "M", "M1", "M2", "QSC", "ASC", "Mc", "FAP_stem", "FAP_remod", "EC"]

CELL_MAP_BASE: dict[str, str] = {
    "Neutrophils": "N",
    "Ly6c Monocytes": "M",
    "M0/M Monocytes": "M",
    "M1a Macrophages": "M1",
    "M1b Macrophages": "M1",
    "M2 Macrophages": "M2",
    "QSCs": "QSC",
    "ASCs": "ASC",
    "Differentiating Myocytes": "Mc",
    "FAPs (Stem)": "FAP_stem",
    "FAPs (Pro-remodeling)": "FAP_remod",
    "Endothelial": "EC",
}


@dataclass(frozen=True)
class IngestionAudit:
    raw_file: str
    sha256: str
    sha256_verified: bool
    mckellar_total_raw_cells: int
    mckellar_replicates: int
    demicheli_total_raw_cells: int
    demicheli_replicates_all: int
    demicheli_replicates_non_facs: int
    demicheli_replicates_facs: int
    mom_monocytes_typo_cells_recovered: int
    fix_mom_monocytes_typo: bool
    demicheli_d0_facs_collision_replicates: list[str]


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_day(dataset: str, replicate: str) -> float:
    if dataset == "McKellar":
        parts = replicate.split("_")
        if parts[1] == "D3" and len(parts) > 2 and parts[2] == "5":
            return 3.5
        return float(parts[1][1:])
    # DeMicheli format: D0_A, D0_FACS_01, D2_C, etc.
    return float(replicate.split("_")[0][1:])


def _read_raw_sheet(wb: openpyxl.Workbook, sheet_name: str) -> pd.DataFrame:
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    # Row 0 is a descriptive title, Row 1 is the header: dataset, replicate, cell_type, cell_count
    header = [str(c).strip() for c in rows[1][:4]]
    records = []
    for row in rows[2:]:
        if row[0] is None or row[1] is None or row[2] is None or row[3] is None:
            continue
        records.append(
            {
                "dataset": str(row[0]).strip(),
                "replicate": str(row[1]).strip(),
                "cell_type_raw": str(row[2]).strip(),
                "cell_count": round(float(row[3])),
            }
        )
    df = pd.DataFrame(records)
    if header[:4] != ["dataset", "replicate", "cell_type", "cell_count"]:
        raise ValueError(f"Unexpected header in sheet {sheet_name}: {header}")
    df["day"] = [
        _parse_day(ds, rep) for ds, rep in zip(df["dataset"], df["replicate"], strict=True)
    ]
    df["is_facs"] = df["replicate"].str.contains("FACS", case=False)
    return df


def load_raw_datasets(
    xlsx_path: Path,
    *,
    verify_checksum: bool = True,
    fix_mom_monocytes_typo: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame, IngestionAudit]:
    """Load unmodified raw cell count tables for McKellar (Sheet A) and De Micheli (Sheet B)."""
    sha = compute_sha256(xlsx_path)
    sha_ok = sha == EXPECTED_RAW_SHA256
    if verify_checksum and not sha_ok:
        raise ValueError(
            f"SHA-256 mismatch for {xlsx_path}: got {sha}, expected {EXPECTED_RAW_SHA256}"
        )

    wb = openpyxl.load_workbook(xlsx_path, data_only=True, read_only=True)
    try:
        mck_raw = _read_raw_sheet(wb, "A")
        dem_raw = _read_raw_sheet(wb, "B")
    finally:
        wb.close()

    typo_cells = int(dem_raw.loc[dem_raw["cell_type_raw"] == "Mo/M Monocytes", "cell_count"].sum())

    cell_map = dict(CELL_MAP_BASE)
    if fix_mom_monocytes_typo:
        cell_map["Mo/M Monocytes"] = "M"

    for df in (mck_raw, dem_raw):
        df["state"] = df["cell_type_raw"].map(cell_map)

    dem_reps = dem_raw[["replicate", "is_facs"]].drop_duplicates()
    # Forensic check: replicates with >= 3 underscore segments (D0_FACS_01, D0_FACS_02)
    # that collided in published S1_Code.py line 106 (Temp = UDR.split('_'); [Temp[0], Temp[1]])
    collided = sorted(
        r for r in dem_reps["replicate"].tolist() if len(r.split("_")) > 2
    )
    audit = IngestionAudit(
        raw_file=str(xlsx_path),
        sha256=sha,
        sha256_verified=sha_ok,
        mckellar_total_raw_cells=int(mck_raw["cell_count"].sum()),
        mckellar_replicates=int(mck_raw["replicate"].nunique()),
        demicheli_total_raw_cells=int(dem_raw["cell_count"].sum()),
        demicheli_replicates_all=len(dem_reps),
        demicheli_replicates_non_facs=int((~dem_reps["is_facs"]).sum()),
        demicheli_replicates_facs=int(dem_reps["is_facs"].sum()),
        mom_monocytes_typo_cells_recovered=typo_cells if fix_mom_monocytes_typo else 0,
        fix_mom_monocytes_typo=fix_mom_monocytes_typo,
        demicheli_d0_facs_collision_replicates=collided,
    )
    return mck_raw, dem_raw, audit


def aggregate_replicates(
    raw_df: pd.DataFrame,
    states: list[str],
    *,
    subset: Literal["all", "non_facs", "facs_only"] = "all",
    denominator: Literal["total_library", "subset"] = "total_library",
) -> pd.DataFrame:
    """Compute per-replicate cell counts and proportions over `states`.

    denominator:
      - 'total_library' (default): divide by total sequenced cells in the replicate across
        all cell types. Guarantees exact mathematical invariance of Martinez-calibrated
        target abundances between 7-state and 10-state benchmarks and avoids subset-sparsity
        amplification artifacts.
      - 'subset': divide by sum of modeled `states` only (matches Al-Ghazawi 2025 Sheet E
        for exact legacy audit reproduction).

    Returns DataFrame with columns:
    [dataset, day, replicate, is_facs, state, count, proportion, proportion_subset]
    """
    df = raw_df.copy()
    if subset == "non_facs":
        df = df.loc[~df["is_facs"]]
    elif subset == "facs_only":
        df = df.loc[df["is_facs"]]

    total_library = (
        df.groupby("replicate", as_index=False)["cell_count"]
        .sum()
        .rename(columns={"cell_count": "library_total"})
    )

    df_sub = df.loc[df["state"].isin(states)].copy()
    meta = df[["dataset", "day", "replicate", "is_facs"]].drop_duplicates().sort_values(
        ["day", "replicate"]
    )

    grouped = (
        df_sub.groupby(["replicate", "state"], as_index=False)["cell_count"]
        .sum()
        .rename(columns={"cell_count": "count"})
    )

    # Full Cartesian grid (every replicate x every modeled state, zero-filled)
    grid = meta.merge(pd.DataFrame({"state": states}), how="cross")
    out = grid.merge(grouped, on=["replicate", "state"], how="left")
    out = out.merge(total_library, on="replicate", how="left")
    out["count"] = out["count"].fillna(0).astype(int)

    subset_totals = out.groupby("replicate")["count"].transform("sum")
    out["proportion_subset"] = np.where(subset_totals > 0, out["count"] / subset_totals, 0.0)
    if denominator == "total_library":
        out["proportion"] = np.where(
            out["library_total"] > 0, out["count"] / out["library_total"], 0.0
        )
    else:
        out["proportion"] = out["proportion_subset"]

    return out.drop(columns=["library_total"]).sort_values(["day", "replicate", "state"]).reset_index(drop=True)


def summarize_and_calibrate(
    rep_df: pd.DataFrame,
    *,
    targets_mm: dict[float, float] | None = None,
) -> pd.DataFrame:
    """Aggregate across biological replicates per day and compute BOTH:
    - prop_mean, prop_std (pure observed/derived compositional proportions)
    - target_mean, target_std (Martinez 2010 anchored cells/mm3)
    """
    anchors = targets_mm if targets_mm is not None else MARTINEZ_TARGETS_CELLS_PER_MM3

    summary = (
        rep_df.groupby(["dataset", "day", "state"], as_index=False)
        .agg(
            n_replicates=("replicate", "nunique"),
            count_total=("count", "sum"),
            prop_mean=("proportion", "mean"),
            # ddof=0 matches Al-Ghazawi et al. (2025) numpy.std default for exact auditability;
            # we also store prop_sd_unbiased (ddof=1) for statistical reporting.
            prop_std=("proportion", lambda s: float(np.std(s, ddof=0))),
            prop_sd_unbiased=("proportion", lambda s: float(np.std(s, ddof=1)) if len(s) > 1 else 0.0),
        )
        .sort_values(["day", "state"])
        .reset_index(drop=True)
    )

    summary["scale_factor"] = 0.0
    summary["target_mean"] = 0.0
    summary["target_std"] = 0.0
    summary["target_sd_unbiased"] = 0.0

    for day, grp in summary.groupby("day"):
        m_prop = float(grp.loc[grp["state"].isin(["M", "M1", "M2"]), "prop_mean"].sum())
        if m_prop <= 0.0:
            raise ValueError(f"Zero monocyte/macrophage proportion at day {day}; cannot anchor scale.")
        scale = anchors[float(day)] / m_prop
        idx = summary["day"] == day
        summary.loc[idx, "scale_factor"] = scale
        summary.loc[idx, "target_mean"] = summary.loc[idx, "prop_mean"] * scale
        summary.loc[idx, "target_std"] = summary.loc[idx, "prop_std"] * scale
        summary.loc[idx, "target_sd_unbiased"] = summary.loc[idx, "prop_sd_unbiased"] * scale

    return summary


def pivot_matrix(
    summary_df: pd.DataFrame,
    states: list[str],
    value_col: str = "target_mean",
) -> tuple[np.ndarray, np.ndarray]:
    """Return sorted (days_array, matrix[n_days, n_states])."""
    piv = summary_df.pivot(index="day", columns="state", values=value_col).sort_index()
    days = piv.index.to_numpy(dtype=float)
    mat = piv[states].to_numpy(dtype=float)
    return days, mat

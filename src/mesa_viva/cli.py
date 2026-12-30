"""Command-line interface for reproducible Mesa Viva execution and audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mesa_viva.data.ingestion import load_raw_datasets
from mesa_viva.export.bundle import export_experiment_bundle
from mesa_viva.validation.pipeline import run_full_experiment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mesa-viva",
        description="Mesa Viva — auditable multiscale muscle-regeneration prototype",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Verify raw data SHA-256 and print forensic ingestion audit")
    p_audit.add_argument("--raw", type=Path, default=Path("data/raw/S1_Data_AlGhazawi2025.xlsx"))

    p_run = sub.add_parser("run", help="Run full zero-leakage calibration, retrospective external evaluation, PRCC, and export")
    p_run.add_argument("--raw", type=Path, default=Path("data/raw/S1_Data_AlGhazawi2025.xlsx"))
    p_run.add_argument("--out", type=Path, default=Path("data/processed"))
    p_run.add_argument("--n-boot", type=int, default=24)
    p_run.add_argument("--n-prcc", type=int, default=180)
    p_run.add_argument("--seed", type=int, default=20261230)

    p_serve = sub.add_parser("serve", help="Serve the local workbench on loopback")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--web-dir", type=Path, default=Path("web"))

    p_sat = sub.add_parser("saturable", help="Evaluate the isolated saturable hypothesis")
    p_sat.add_argument("--signal", type=float, required=True)
    p_sat.add_argument("--k", type=float, required=True)
    p_sat.add_argument("--amax", type=float, required=True)

    args = parser.parse_args(argv)

    if args.command == "serve":
        from mesa_viva.server import serve

        return serve(host=args.host, port=args.port, web_dir=args.web_dir)

    if args.command == "saturable":
        from mesa_viva.server import saturable_experiment

        print(json.dumps(saturable_experiment(args.signal, args.k, args.amax), indent=2))
        return 0

    if args.command == "audit":
        _, _, audit = load_raw_datasets(args.raw, verify_checksum=True, fix_mom_monocytes_typo=True)
        print(json.dumps(audit.__dict__, indent=2))
        return 0

    if args.command == "run":
        result = run_full_experiment(
            args.raw, n_boot=args.n_boot, n_prcc=args.n_prcc, seed=args.seed
        )
        exported = export_experiment_bundle(result, args.out)
        print(
            json.dumps(
                {
                    "status": "ok",
                    "runtime_seconds": result["meta"]["runtime_seconds"],
                    "invariants": result["invariants"],
                    "exported_files": sorted(exported.keys()),
                },
                indent=2,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

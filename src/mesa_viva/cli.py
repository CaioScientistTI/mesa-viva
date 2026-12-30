"""Command-line interface for reproducible Mesa Viva execution and audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mesa_viva.models.saturable import Parameters, experiment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mesa-viva",
        description="Mesa Viva — Auditable Multiscale Skeletal Muscle Regeneration Platform",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Verify raw data SHA-256 and print forensic ingestion audit")
    p_audit.add_argument("--raw", type=Path, default=Path("data/raw/S1_Data_AlGhazawi2025.xlsx"))

    p_run = sub.add_parser("run", help="Run full zero-leakage calibration, blind validation, PRCC, and export")
    p_run.add_argument("--raw", type=Path, default=Path("data/raw/S1_Data_AlGhazawi2025.xlsx"))
    p_run.add_argument("--out", type=Path, default=Path("data/processed"))
    p_run.add_argument("--n-boot", type=int, default=24)
    p_run.add_argument("--n-prcc", type=int, default=180)
    p_run.add_argument("--seed", type=int, default=20261230)

    p_sat = sub.add_parser("saturable", help="Modelo saturável didático, não calibrado")
    p_sat.add_argument("--signal", type=float, default=0.7)
    p_sat.add_argument("--k", type=float, default=0.5)
    p_sat.add_argument("--amax", type=float, default=100.0)

    p_srv = sub.add_parser(
        "serve",
        help="Servir a bancada visual web/ conectada ao motor Python local (sem duplicar equações em JS)",
    )
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8765)
    p_srv.add_argument("--web-dir", type=Path, default=None)

    args = parser.parse_args(argv)

    if args.command == "saturable":
        try:
            result = experiment(args.signal, Parameters(k=args.k, amax=args.amax))
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0

    if args.command == "serve":
        from mesa_viva.server import run_server

        run_server(host=args.host, port=args.port, web_dir=args.web_dir)
        return 0

    if args.command == "audit":
        from mesa_viva.data.ingestion import load_raw_datasets

        _, _, audit = load_raw_datasets(args.raw, verify_checksum=True, fix_mom_monocytes_typo=True)
        print(json.dumps(audit.__dict__, indent=2))
        return 0

    if args.command == "run":
        from mesa_viva.export.bundle import export_experiment_bundle
        from mesa_viva.validation.pipeline import run_full_experiment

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

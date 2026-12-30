"""Embed processed JSON payload AND Python-computed saturable reference contract
into web/index.html so the scientific workbench runs cleanly offline without
CORS failures and without ever duplicating the saturable equation in JavaScript.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mesa_viva.server import build_workbench_saturable_response

START_MARKER = "<!-- MESA_VIVA_EMBEDDED_DATA_START -->"
END_MARKER = "<!-- MESA_VIVA_EMBEDDED_DATA_END -->"

SAT_START_MARKER = "<!-- MESA_VIVA_SATURABLE_REF_START -->"
SAT_END_MARKER = "<!-- MESA_VIVA_SATURABLE_REF_END -->"


def _replace_marker_block(html: str, start: str, end: str, tag_id: str, payload: object) -> str:
    if start not in html or end not in html:
        raise ValueError(f"Markers {start}..{end} not found in HTML")
    compact = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    compact = compact.replace("</", "<\\/")
    prefix, rest = html.split(start, 1)
    _, suffix = rest.split(end, 1)
    block = f'{start}\n<script id="{tag_id}" type="application/json">{compact}</script>\n{end}'
    return prefix + block + suffix


def embed_data(json_path: Path, html_path: Path, out_html_path: Path | None = None) -> None:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    html = html_path.read_text(encoding="utf-8")

    html = _replace_marker_block(html, START_MARKER, END_MARKER, "mesa-viva-data", payload)

    if SAT_START_MARKER in html and SAT_END_MARKER in html:
        sat_ref = build_workbench_saturable_response()
        html = _replace_marker_block(
            html, SAT_START_MARKER, SAT_END_MARKER, "mesa-viva-saturable-reference", sat_ref
        )

    target = out_html_path if out_html_path is not None else html_path
    target.write_text(html, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Embed Mesa Viva multiscale JSON and Python saturable reference into web/index.html"
    )
    parser.add_argument(
        "--json", type=Path, default=Path("data/processed/mesa_viva_workbench_data.json")
    )
    parser.add_argument("--html", type=Path, default=Path("web/index.html"))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    embed_data(args.json, args.html, args.out)
    print(f"Embedded {args.json} + Python saturable reference -> {args.out or args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

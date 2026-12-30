"""Embed processed JSON payload into web/index.html so the scientific workbench
runs 100% offline via file:// or GitHub Pages without CORS fetch failures,
while still supporting live JSON upload and CSV/JSON export.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

START_MARKER = "<!-- MESA_VIVA_EMBEDDED_DATA_START -->"
END_MARKER = "<!-- MESA_VIVA_EMBEDDED_DATA_END -->"


def embed_data(json_path: Path, html_path: Path, out_html_path: Path | None = None) -> None:
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    compact_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    # Prevent accidental </script> sequence inside JSON string literals
    compact_json = compact_json.replace("</", "<\\/")

    html = html_path.read_text(encoding="utf-8")
    if html.count(START_MARKER) != 1 or html.count(END_MARKER) != 1:
        raise ValueError(f"Expected exactly one marker pair in {html_path}")

    prefix, rest = html.split(START_MARKER, 1)
    _, suffix = rest.split(END_MARKER, 1)
    block = (
        f"{START_MARKER}\n"
        f'<script id="mesa-viva-data" type="application/json">{compact_json}</script>\n'
        f"{END_MARKER}"
    )
    target = out_html_path if out_html_path is not None else html_path
    target.write_text(prefix + block + suffix, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Embed Mesa Viva JSON data into web/index.html")
    parser.add_argument("--json", type=Path, default=Path("data/processed/mesa_viva_workbench_data.json"))
    parser.add_argument("--html", type=Path, default=Path("web/index.html"))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    embed_data(args.json, args.html, args.out)
    print(f"Embedded {args.json} -> {args.out or args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

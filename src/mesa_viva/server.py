"""Local-only workbench server and saturable-hypothesis API.

The saturable model is deliberately isolated from the calibrated ODE. It is a
mathematical hypothesis in arbitrary units, with no observations attached.
"""

from __future__ import annotations

import hashlib
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

MODEL_VERSION = "satellite-saturable/1.0.0"
REFERENCE = {"signal": 0.7, "k": 0.5, "amax": 100.0}
MAX_BODY_BYTES = 16_384
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


def _number(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _validate(signal: object, k: object, amax: object) -> tuple[float, float, float]:
    s, kk, aa = _number(signal, "signal"), _number(k, "k"), _number(amax, "amax")
    if not 0.0 <= s <= 1.0:
        raise ValueError("signal must be between 0 and 1")
    if not 1e-6 <= kk <= 1e6:
        raise ValueError("k must be between 1e-6 and 1e6")
    if not 1e-6 <= aa <= 1e6:
        raise ValueError("amax must be between 1e-6 and 1e6")
    return s, kk, aa


def _response(signal: float, k: float, amax: float) -> float:
    return amax * signal / (k + signal) if signal else 0.0


def saturable_experiment(signal: object, k: object, amax: object) -> dict:
    """Return the hypothesis contract consumed by web/saturable.js."""
    s, kk, aa = _validate(signal, k, amax)
    curve = [
        {"signal": i / 100, "response": _response(i / 100, kk, aa)}
        for i in range(101)
    ]
    reference_curve = [
        {
            "signal": i / 100,
            "response": _response(i / 100, REFERENCE["k"], REFERENCE["amax"]),
        }
        for i in range(101)
    ]
    response = _response(s, kk, aa)
    reference_response = _response(
        REFERENCE["signal"], REFERENCE["k"], REFERENCE["amax"]
    )
    config = {"model_version": MODEL_VERSION, "signal": s, "k": kk, "amax": aa}
    digest = hashlib.sha256(
        json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "experiment": {
            "model_version": MODEL_VERSION,
            "epistemic_level": "hypothesis",
            "biologically_validated": False,
            "observations": None,
            "signal": s,
            "parameters": {"k": kk, "amax": aa},
            "response": response,
            "reference": {**REFERENCE, "response": reference_response},
            "delta_reference": response - reference_response,
            "configuration_sha256": digest,
            "curve": curve,
        },
        "reference_curve": reference_curve,
        "derived_diagnostics": {
            "marginal_gain_dA_dS": aa * kk / ((kk + s) ** 2),
            "response_at_s1": _response(1.0, kk, aa),
        },
        "contextual_suggestions": [
            {
                "question_pt": "Qual observação distinguiria saturação de outra cinética?",
                "question_en": "Which observation would distinguish saturation from other kinetics?",
                "required_evidence_pt": "dose-resposta experimental com réplicas e incerteza",
                "required_evidence_en": "replicated experimental dose-response with uncertainty",
            }
        ],
        "reproducibility": {
            "cli_command": (
                f"mesa-viva saturable --signal {s!r} --k {kk!r} --amax {aa!r}"
            )
        },
    }


def create_server(
    host: str = "127.0.0.1", port: int = 8765, web_dir: Path | None = None
) -> ThreadingHTTPServer:
    root = (web_dir or Path("web")).resolve()

    class Handler(BaseHTTPRequestHandler):
        server_version = "MesaVivaLocal/1.0"

        def log_message(self, format: str, *args: object) -> None:
            return

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                "connect-src 'self'; object-src 'none'; base-uri 'none'",
            )
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, status: int, payload: dict) -> None:
            self._send(
                status,
                json.dumps(payload, ensure_ascii=False).encode(),
                "application/json; charset=utf-8",
            )

        def _experiment_from_query(self, query: str) -> dict:
            values = parse_qs(query, keep_blank_values=True)
            try:
                return saturable_experiment(
                    float(values.get("signal", [REFERENCE["signal"]])[0]),
                    float(values.get("k", [REFERENCE["k"]])[0]),
                    float(values.get("amax", [REFERENCE["amax"]])[0]),
                )
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(str(exc)) from exc

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            if path == "/api/health":
                self._json(200, {"status": "ok", "scope": "local-only"})
                return
            if path == "/api/saturable/experiment":
                try:
                    self._json(200, self._experiment_from_query(parsed.query))
                except ValueError as exc:
                    self._json(400, {"error": str(exc)})
                return
            relative = "index.html" if path in ("", "/") else path.lstrip("/")
            candidate = (root / relative).resolve()
            if root not in candidate.parents and candidate != root:
                self._json(404, {"error": "not found"})
                return
            content_type = STATIC_TYPES.get(candidate.suffix.lower())
            if content_type is None or not candidate.is_file():
                self._json(404, {"error": "not found"})
                return
            self._send(200, candidate.read_bytes(), content_type)

        def do_HEAD(self) -> None:  # noqa: N802
            self.do_GET()

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/api/saturable/experiment":
                self._json(404, {"error": "not found"})
                return
            if "application/json" not in self.headers.get("Content-Type", ""):
                self._json(415, {"error": "Content-Type must be application/json"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY_BYTES:
                self._json(413, {"error": "request body too large"})
                return
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(payload, dict):
                    raise ValueError("JSON object required")
                result = saturable_experiment(
                    payload.get("signal"), payload.get("k"), payload.get("amax")
                )
            except (json.JSONDecodeError, ValueError) as exc:
                self._json(400, {"error": str(exc)})
                return
            self._json(200, result)

    return ThreadingHTTPServer((host, port), Handler)


def serve(host: str = "127.0.0.1", port: int = 8765, web_dir: Path | None = None) -> int:
    server = create_server(host=host, port=port, web_dir=web_dir)
    print(f"Mesa Viva local: http://{host}:{server.server_address[1]}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0

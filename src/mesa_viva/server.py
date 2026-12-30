"""Local zero-dependency HTTP API & static workbench server for Mesa Viva.

Architectural guarantee (per docs/06_MODELO_SATURAVEL.md handoff):
- Executes `mesa_viva.models.saturable.experiment` directly in Python as the
  single authoritative mathematical engine (never duplicated in JavaScript).
- Strictly isolated from the calibrated 12-state ODE, raw datasets, and
  run_manifest.json artifacts.
"""

from __future__ import annotations

import functools
import json
import math
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from mesa_viva.models.saturable import MODEL_VERSION, Parameters, experiment

DEFAULT_REFERENCE_SIGNAL = 0.7
DEFAULT_REFERENCE_K = 0.5
DEFAULT_REFERENCE_AMAX = 100.0


def _parse_finite_float(raw: Any, field_name: str) -> float:
    """Strictly parse a JSON or query parameter into a finite float (reject booleans/NaN/Inf)."""
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"Parâmetro '{field_name}' inválido: informe um número finito.")
    if isinstance(raw, str):
        stripped = raw.strip().replace(",", ".")
        if not stripped:
            raise ValueError(f"Parâmetro '{field_name}' ausente.")
        try:
            val = float(stripped)
        except ValueError as exc:
            raise ValueError(f"Parâmetro '{field_name}' não é numérico: {raw!r}.") from exc
    elif isinstance(raw, (int, float)):
        val = float(raw)
    else:
        raise ValueError(f"Tipo inválido para '{field_name}'.")
    if not math.isfinite(val):
        raise ValueError(f"Parâmetro '{field_name}' deve ser finito (não NaN/Inf).")
    return val


def build_contextual_suggestions(result: dict[str, Any]) -> list[dict[str, str]]:
    """Build bilingual, strictly hypothesis-labeled investigation suggestions derived
    from the Python experiment output and its deltas relative to reference.

    Never fabricates empirical results; always pairs an investigative question
    with the experimental evidence required to test it.
    """
    signal = float(result["signal"])
    k = float(result["parameters"]["k"])
    amax = float(result["parameters"]["amax"])

    suggestions: list[dict[str, str]] = [
        {
            "id": "base_saturation_vs_linear",
            "epistemic_level": "hypothesis",
            "trigger": "baseline",
            "trigger_label_pt": "Base do modelo saturável",
            "trigger_label_en": "Saturable model baseline",
            "question_pt": result["suggestions"][0]["question"],
            "question_en": "Does the response saturate or does a linear model explain the data?",
            "required_evidence_pt": result["suggestions"][0]["required_evidence"],
            "required_evidence_en": "Dose-response data with independent biological replicates.",
        },
        {
            "id": "base_duration_effect",
            "epistemic_level": "hypothesis",
            "trigger": "baseline",
            "trigger_label_pt": "Base do modelo saturável",
            "trigger_label_en": "Saturable model baseline",
            "question_pt": result["suggestions"][1]["question"],
            "question_en": "Does stimulus duration alter the activation response?",
            "required_evidence_pt": result["suggestions"][1]["required_evidence"],
            "required_evidence_en": "Time-resolved measurements across comparable stimulus intensities.",
        },
    ]

    if signal == 0.0:
        suggestions.append(
            {
                "id": "delta_zero_signal_basal",
                "epistemic_level": "hypothesis",
                "trigger": "signal_zero",
                "trigger_label_pt": "S = 0,00 (extremo inferior)",
                "trigger_label_en": "S = 0.00 (lower boundary)",
                "question_pt": "Células satélites quiescentes têm resposta estritamente nula sem estímulo (A(0) = 0) ou há ativação basal constitutiva?",
                "question_en": "Do quiescent satellite cells show strictly zero activation without stimulus (A(0) = 0), or is there constitutive basal activity?",
                "required_evidence_pt": "Controles não estimulados (veículo) com réplicas biológicas independentes e detecção de linha de base (ex.: Pax7+/MyoD+).",
                "required_evidence_en": "Unstimulated vehicle controls with independent biological replicates and baseline readout (e.g., Pax7+/MyoD+).",
            }
        )
    elif signal >= 0.85:
        suggestions.append(
            {
                "id": "delta_high_signal_plateau",
                "epistemic_level": "hypothesis",
                "trigger": "signal_high_saturation",
                "trigger_label_pt": f"S = {signal:.2f} (região de ganho marginal decrescente)",
                "trigger_label_en": f"S = {signal:.2f} (diminishing marginal gain regime)",
                "question_pt": "Em intensidades altas, a resposta se estabiliza suavemente (hiperbólica, Hill n=1) ou exibe limiar cooperativo/inibição por excesso de dose?",
                "question_en": "At high intensities, does activation plateau smoothly (hyperbolic, Hill n=1) or exhibit cooperative switch-like behavior / high-dose inhibition?",
                "required_evidence_pt": "Titulação cobrindo concentrações acima do platô aparente e comparação pré-especificada entre modelos linear, Michaelis-Menten e Hill.",
                "required_evidence_en": "Dose titration extending beyond the apparent plateau with prespecified comparison of linear, Michaelis-Menten, and Hill models.",
            }
        )
    elif signal <= 0.25:
        suggestions.append(
            {
                "id": "delta_low_signal_threshold",
                "epistemic_level": "hypothesis",
                "trigger": "signal_low",
                "trigger_label_pt": f"S = {signal:.2f} (regime de baixa intensidade)",
                "trigger_label_en": f"S = {signal:.2f} (low-intensity regime)",
                "question_pt": "Existe um limiar mínimo de estímulo abaixo do qual a ativação não ocorre, ou a transição a partir de zero é contínua?",
                "question_en": "Is there a minimum stimulus threshold below which activation fails to trigger, or is the rise from zero continuous?",
                "required_evidence_pt": "Ensaio de sensibilidade em baixas doses com alta resolução de réplicas e controle de ruído basal.",
                "required_evidence_en": "Low-dose sensitivity assay with sufficient biological replicates and baseline noise quantification.",
            }
        )

    if abs(k - DEFAULT_REFERENCE_K) > 1e-9:
        if k < DEFAULT_REFERENCE_K:
            suggestions.append(
                {
                    "id": "delta_k_decreased",
                    "epistemic_level": "hypothesis",
                    "trigger": "k_decreased",
                    "trigger_label_pt": f"K reduzido ({DEFAULT_REFERENCE_K:.2f} → {k:.2f})",
                    "trigger_label_en": f"K decreased ({DEFAULT_REFERENCE_K:.2f} → {k:.2f})",
                    "question_pt": "Que fator biológico reduziria a constante aparente K (maior sensibilidade inicial): afinidade de receptor, expressão de co-receptores ou disponibilidade do ligante?",
                    "question_en": "Which biological mechanism would lower apparent K (higher initial sensitivity): receptor affinity, co-receptor abundance, or ligand bioavailability?",
                    "required_evidence_pt": "Curvas completas de EC50 em condições pareadas (ex.: idade, expressão de receptores ou bloqueio de co-receptores) sem confundir K com Amax.",
                    "required_evidence_en": "Full EC50 curves under matched conditions (e.g., age, receptor density, or co-receptor perturbation) verifying K–Amax identifiability.",
                }
            )
        else:
            suggestions.append(
                {
                    "id": "delta_k_increased",
                    "epistemic_level": "hypothesis",
                    "trigger": "k_increased",
                    "trigger_label_pt": f"K elevado ({DEFAULT_REFERENCE_K:.2f} → {k:.2f})",
                    "trigger_label_en": f"K increased ({DEFAULT_REFERENCE_K:.2f} → {k:.2f})",
                    "question_pt": "O aumento de K (menor sensibilidade aparente) corresponderia a dessensibilização de receptor, sequestro pela matriz extracelular ou sinalização inibitória competitiva?",
                    "question_en": "Would a higher K (lower apparent sensitivity) reflect receptor desensitization, extracellular matrix sequestration, or competitive inhibition?",
                    "required_evidence_pt": "Ensaios de deslocamento de dose-resposta na presença/ausência de inibidores competitivos ou matriz alterada.",
                    "required_evidence_en": "Dose-response shift assays with and without competitive antagonists or altered ECM composition.",
                }
            )

    if abs(amax - DEFAULT_REFERENCE_AMAX) > 1e-9:
        direction_pt = "elevada" if amax > DEFAULT_REFERENCE_AMAX else "reduzida"
        direction_en = "increased" if amax > DEFAULT_REFERENCE_AMAX else "reduced"
        suggestions.append(
            {
                "id": "delta_amax_shifted",
                "epistemic_level": "hypothesis",
                "trigger": "amax_changed",
                "trigger_label_pt": f"Amax {direction_pt} ({DEFAULT_REFERENCE_AMAX:.1f} → {amax:.1f} u.a.)",
                "trigger_label_en": f"Amax {direction_en} ({DEFAULT_REFERENCE_AMAX:.1f} → {amax:.1f} a.u.)",
                "question_pt": "Alterações na assíntota matemática Amax refletem mudança na competência celular intrínseca, no tamanho do pool responsivo ou limitação técnica do ensaio?",
                "question_en": "Would changes in the mathematical asymptote Amax reflect intrinsic cellular competence, responsive pool size, or assay readout ceiling?",
                "required_evidence_pt": "Quantificação em célula única com controle positivo saturante e verificação de linearidade do marcador de leitura.",
                "required_evidence_en": "Single-cell quantification paired with saturating positive controls and verification of assay readout linearity.",
            }
        )

    return suggestions


def build_workbench_saturable_response(
    signal: float = DEFAULT_REFERENCE_SIGNAL,
    k: float = DEFAULT_REFERENCE_K,
    amax: float = DEFAULT_REFERENCE_AMAX,
) -> dict[str, Any]:
    """Execute the authoritative Python `experiment()` for current and fixed reference,
    returning a self-contained envelope for the Mesa Viva workbench without mutating
    `experiment()`'s original contract.
    """
    params = Parameters(k=k, amax=amax)
    current = experiment(signal, params)
    reference_full = experiment(
        DEFAULT_REFERENCE_SIGNAL,
        Parameters(k=DEFAULT_REFERENCE_K, amax=DEFAULT_REFERENCE_AMAX),
    )

    # Exact mathematical derivative dA/dS = Amax * K / (K + S)^2 computed in Python
    marginal_gain = params.amax * params.k / ((params.k + float(signal)) ** 2)
    boundary_s1 = float(current["curve"][-1]["response"])
    ref_boundary_s1 = float(reference_full["curve"][-1]["response"])

    cli_cmd = (
        f"mesa-viva saturable --signal {float(signal):.4g} "
        f"--k {params.k:.4g} --amax {params.amax:.4g}"
    )

    return {
        "api_schema_version": "1.0.0",
        "authoritative_engine": "python:mesa_viva.models.saturable.experiment",
        "model_version": MODEL_VERSION,
        "isolated_from_ode_v1": True,
        "experiment": current,
        "reference_curve": reference_full["curve"],
        "reference_configuration_sha256": reference_full["configuration_sha256"],
        "derived_diagnostics": {
            "marginal_gain_dA_dS": marginal_gain,
            "response_at_s1": boundary_s1,
            "reference_response_at_s1": ref_boundary_s1,
            "fraction_of_asymptote_at_signal": current["response"] / params.amax,
            "note_pt": "Diagnósticos matemáticos derivados exclusivamente da equação hipotética; não são medidas biológicas.",
            "note_en": "Mathematical diagnostics derived strictly from the hypothetical equation; not biological measurements.",
        },
        "contextual_suggestions": build_contextual_suggestions(current),
        "reproducibility": {
            "cli_command": cli_cmd,
            "configuration_sha256": current["configuration_sha256"],
            "hash_scope_pt": "SHA-256 da configuração paramétrica ilustrativa (não de dados experimentais).",
            "hash_scope_en": "SHA-256 of the illustrative parameter configuration (not experimental data).",
        },
    }


class MesaVivaRequestHandler(SimpleHTTPRequestHandler):
    """Serves `web/` static files and the local Python saturable model API."""

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _handle_saturable_request(self, raw_signal: Any, raw_k: Any, raw_amax: Any) -> None:
        try:
            signal = _parse_finite_float(raw_signal, "signal")
            k = _parse_finite_float(raw_k, "k")
            amax = _parse_finite_float(raw_amax, "amax")
            payload = build_workbench_saturable_response(signal=signal, k=k, amax=amax)
        except ValueError as exc:
            self._send_json(
                {
                    "error": "invalid_parameters",
                    "detail": str(exc),
                    "message_pt": str(exc),
                    "message_en": (
                        "Invalid parameters: signal must be finite in [0, 1], "
                        f"and K, Amax must be finite and > 0. ({exc})"
                    ),
                },
                status=HTTPStatus.BAD_REQUEST,
            )
            return
        self._send_json(payload, status=HTTPStatus.OK)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(
                {
                    "status": "ok",
                    "authoritative_engine": "python:mesa_viva.models.saturable.experiment",
                    "saturable_model_version": MODEL_VERSION,
                }
            )
            return

        if parsed.path == "/api/saturable/reference":
            self._send_json(build_workbench_saturable_response())
            return

        if parsed.path == "/api/saturable/experiment":
            qs = parse_qs(parsed.query, keep_blank_values=True)
            raw_signal = qs.get("signal", [DEFAULT_REFERENCE_SIGNAL])[0]
            raw_k = qs.get("k", [DEFAULT_REFERENCE_K])[0]
            raw_amax = qs.get("amax", [DEFAULT_REFERENCE_AMAX])[0]
            self._handle_saturable_request(raw_signal, raw_k, raw_amax)
            return

        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/saturable/experiment":
            self._send_json(
                {"error": "not_found", "detail": f"Unknown endpoint: {parsed.path}"},
                status=HTTPStatus.NOT_FOUND,
            )
            return

        try:
            content_len = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_len = 0
        if content_len <= 0 or content_len > 65536:
            self._send_json(
                {
                    "error": "invalid_body",
                    "message_pt": "Corpo JSON ausente ou excede o limite permitido.",
                    "message_en": "Missing or oversized JSON request body.",
                },
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        raw_body = self.rfile.read(content_len)
        try:
            body = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(
                {
                    "error": "invalid_json",
                    "message_pt": f"JSON inválido: {exc}",
                    "message_en": f"Invalid JSON payload: {exc}",
                },
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        if not isinstance(body, dict):
            self._send_json(
                {
                    "error": "invalid_json",
                    "message_pt": "O corpo da requisição deve ser um objeto JSON.",
                    "message_en": "Request body must be a JSON object.",
                },
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        self._handle_saturable_request(
            body.get("signal", DEFAULT_REFERENCE_SIGNAL),
            body.get("k", DEFAULT_REFERENCE_K),
            body.get("amax", DEFAULT_REFERENCE_AMAX),
        )

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Quiet clean server logging (suppresses noisy per-request stderr spam in tests)
        return


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    web_dir: Path | None = None,
) -> ThreadingHTTPServer:
    """Create a configured local ThreadingHTTPServer serving `web/` + Python API."""
    resolved_dir = web_dir if web_dir is not None else Path(__file__).resolve().parents[2] / "web"
    handler = functools.partial(MesaVivaRequestHandler, directory=str(resolved_dir))
    return ThreadingHTTPServer((host, port), handler)


def run_server(host: str = "127.0.0.1", port: int = 8765, web_dir: Path | None = None) -> None:
    """Start the local Mesa Viva workbench + Python saturable model API server."""
    server = create_server(host=host, port=port, web_dir=web_dir)
    actual_port = server.server_address[1]
    print(f"Mesa Viva workbench + Python API em http://{host}:{actual_port}/", flush=True)
    print(
        f"Endpoint saturável (hipótese isolada): http://{host}:{actual_port}/api/saturable/experiment",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

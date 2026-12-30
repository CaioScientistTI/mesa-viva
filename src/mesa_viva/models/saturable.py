"""Modelo didático saturável; não calibrado para ativação celular."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass

MODEL_VERSION = "satellite-saturable/1.0.0"


@dataclass(frozen=True)
class Parameters:
    """S e K em escala normalizada; amax em unidades arbitrárias."""

    k: float = 0.5
    amax: float = 100.0

    def __post_init__(self) -> None:
        if not math.isfinite(self.k) or self.k <= 0:
            raise ValueError("K deve ser finito e maior que zero.")
        if not math.isfinite(self.amax) or self.amax <= 0:
            raise ValueError("Amax deve ser finito e maior que zero.")


def response(signal: float, params: Parameters = Parameters()) -> float:
    """A(S) = Amax*S/(K+S), com S no domínio didático [0, 1]."""
    if not math.isfinite(signal) or not 0 <= signal <= 1:
        raise ValueError("O sinal normalizado deve estar entre 0 e 1.")
    return params.amax * (signal / (params.k + signal))


def experiment(signal: float = 0.7, params: Parameters = Parameters()) -> dict:
    """Relatório determinístico, separado dos resultados biológicos da v1."""
    value = response(signal, params)
    reference = response(0.7)
    configuration = {
        "model_version": MODEL_VERSION,
        "signal": float(signal),
        "parameters": {key: float(val) for key, val in asdict(params).items()},
    }
    fingerprint = hashlib.sha256(
        json.dumps(configuration, sort_keys=True, allow_nan=False).encode("utf-8")
    ).hexdigest()
    return {
        **configuration,
        "configuration_sha256": fingerprint,
        "phenomenon": "satellite_cell_activation",
        "epistemic_level": "hypothesis",
        "parameter_origin": "illustrative",
        "output_kind": "mathematical_model_output",
        "biologically_validated": False,
        "observations": None,
        "uncertainty_interval": None,
        "signal_unit": "normalized_0_to_1",
        "response_unit": "arbitrary_units",
        "equation": "A(S) = Amax * S / (K + S)",
        "response": value,
        "reference": {
            "signal": 0.7,
            "parameters": asdict(Parameters()),
            "response": reference,
        },
        "delta_reference": value - reference,
        "curve": [
            {"signal": i / 100, "response": response(i / 100, params)}
            for i in range(101)
        ],
        "limitations": [
            "Sem sinal molecular identificado ou dados de dose-resposta.",
            "Não representa proporção de células ativadas.",
            "Não representa tempo, heterogeneidade ou causalidade.",
            "Sem incerteza experimental estimável.",
        ],
        "suggestions": [
            {
                "epistemic_level": "hypothesis",
                "question": "A resposta satura ou um modelo linear explica os dados?",
                "required_evidence": "Dados de dose-resposta com replicação independente.",
            },
            {
                "epistemic_level": "hypothesis",
                "question": "A duração do estímulo altera a resposta?",
                "required_evidence": "Medições temporais em intensidades comparáveis.",
            },
        ],
    }

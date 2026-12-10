"""Motor numérico compartilhado pela CLI e pela interface, sem dependência de UI."""

from .validation import validate_performance, saaty, eligibility, number
from .pairwise import matrix, convert
from .aggregation import aggregate_hierarchy
from .priorities import synthesize
from .sensitivity import criteria_sensitivity, indicator_sensitivity, participant_sensitivity
from .provenance import documentary_warnings, validate_provenance, validate_reviews


def validate_inputs(data, config, mode="recorded", weights=None):
    if mode not in {"recorded", "computed"}:
        raise ValueError("Modo inválido")
    data = dict(data)
    data["performance"] = validate_performance(data["performance"], config)
    if not data.get("reconstructed"):
        validate_provenance(data, config, complete=True)
    validate_reviews(data)
    if len(data["judgments"]) != len(config["participants"]):
        raise ValueError("Quantidade de participantes incompatível")
    weights = weights if weights is not None else config["participant_weights"]
    weights = [number(w, "Peso do participante") for w in weights]
    if (
        len(weights) != len(config["participants"])
        or any(w < 0 for w in weights)
        or sum(weights) <= 0
    ):
        raise ValueError("Pesos dos participantes inválidos")
    from .definition import matrix_plan

    plan = matrix_plan(config)
    total = plan[-1]["stop"]
    preferences = next(m["start"] for m in plan if m["kind"] == "alternatives")
    for q in data["judgments"]:
        expected = total if mode == "recorded" else preferences
        if len(q) < expected or len(q) not in {preferences, total}:
            raise ValueError("Comparações ausentes")
        required = q if mode == "recorded" else q[:preferences]
        for value in required:
            saaty(value)
        if mode == "computed":
            for value in q[preferences:]:
                if value is not None:
                    saaty(value)
    return data, dict(config, effective_weights=weights)


def evaluate(data, config, mode="recorded", weights=None):
    data, config = validate_inputs(data, config, mode, weights)
    from .definition import matrix_plan

    plan = matrix_plan(config)
    weights = config["effective_weights"]
    performance = data["performance"]
    computed = [
        convert(v, s["benefit"], s["ordinal"])
        for v, s in zip(performance, config["indicators"], strict=True)
    ]
    matrices = []
    for q in data["judgments"]:
        ms = []
        for entry in plan:
            if mode == "computed" and entry["kind"] == "alternatives":
                ms.append(computed[entry["indicator"]])
            else:
                ms.append(matrix(entry["size"], q[entry["start"] : entry["stop"]]))
        matrices.append(ms)
    collective = aggregate_hierarchy(matrices, weights)
    all_matrices = matrices + [collective]
    results = [synthesize(ms, config["indicators"]) for ms in all_matrices]
    comparison = [
        synthesize(
            [*[a for a, m in zip(ms, plan, strict=True) if m["kind"] != "alternatives"], *computed],
            config["indicators"],
        )["priorities"]
        for ms in matrices
    ]
    warnings = data.get("warnings", []) + documentary_warnings(data)
    if data["reconstructed"]:
        warnings.append(
            "DEMONSTRAÇÃO RECONSTRUÍDA: não é planilha primária; Q10–Q51 computacionais, sem comprovação documental da validação individual"
        )
    for p, ms in enumerate(results):
        for k, m in enumerate(ms["matrices"]):
            if m["cr"] > config["consistency_limit"]:
                warnings.append(f"RC excedida: perfil {p}, matriz {k}; revisar tríades no JSON")
    eligible = eligibility(performance, config.get("eligibility", {}), config["indicators"])
    if not config.get("eligibility"):
        warnings.append(
            "Elegibilidade não avaliada: este estudo não possui filtros agronômicos configurados"
        )
    if not all(eligible):
        warnings.append(
            "Alternativa inelegível: ranking AHP é diagnóstico; nenhuma recomendação automática"
        )
    sensitivities = {
        "criteria": criteria_sensitivity(results[-1], config),
        "indicators": indicator_sensitivity(results[-1], performance, config),
        "participants": participant_sensitivity(matrices, config, weights),
    }
    return {
        "results": results,
        "matrices": all_matrices,
        "comparison": comparison,
        "warnings": warnings,
        "eligible": eligible,
        "sensitivity": sensitivities,
    }

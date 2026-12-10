"""Motor numérico compartilhado pela CLI e pela interface, sem dependência de UI."""

from .validation import validate_performance, saaty, eligibility
from .pairwise import matrix, convert
from .aggregation import aggregate_hierarchy
from .priorities import synthesize
from .sensitivity import criteria_sensitivity, indicator_sensitivity, participant_sensitivity
from .latex_export import semantic_checks


def evaluate(data, config, mode="recorded", weights=None):
    if mode not in {"recorded", "computed"}:
        raise ValueError("Modo inválido")
    data = dict(data)
    data["performance"] = validate_performance(data["performance"], config)
    if len(data["judgments"]) != len(config["participants"]):
        raise ValueError("Quantidade de participantes incompatível")
    for q in data["judgments"]:
        expected = 51 if mode == "recorded" else 9
        if len(q) < expected or len(q) not in {9, 51}:
            raise ValueError("Comparações ausentes")
        for value in q:
            saaty(value)
    performance = data["performance"]
    weights = weights or config["participant_weights"]
    computed = [
        convert(v, s["benefit"], s["ordinal"])
        for v, s in zip(performance, config["indicators"], strict=True)
    ]
    matrices = []
    for q in data["judgments"]:
        ms = [matrix(4, q[:6]), *[matrix(2, [v]) for v in q[6:9]]]
        ms += (
            computed
            if mode == "computed"
            else [matrix(4, q[9 + 6 * k : 15 + 6 * k]) for k in range(7)]
        )
        matrices.append(ms)
    collective = aggregate_hierarchy(matrices, weights)
    all_matrices = matrices + [collective]
    results = [synthesize(ms, config["indicators"]) for ms in all_matrices]
    comparison = [
        synthesize([*ms[:4], *computed], config["indicators"])["priorities"] for ms in matrices
    ]
    warnings = semantic_checks(results, performance, config) + data.get("warnings", [])
    if data["reconstructed"]:
        warnings.append(
            "DEMONSTRAÇÃO RECONSTRUÍDA: não é planilha primária; Q10–Q51 computacionais, sem comprovação documental da validação individual"
        )
    for p, ms in enumerate(results):
        for k, m in enumerate(ms["matrices"]):
            if m["cr"] > config["consistency_limit"]:
                warnings.append(f"RC excedida: perfil {p}, matriz {k}; revisar tríades no JSON")
    eligible = eligibility(performance, config["eligibility"])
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

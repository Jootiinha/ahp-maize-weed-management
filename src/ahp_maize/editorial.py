"""Verificações do manuscrito de milho; independentes do motor AHP e do LaTeX."""

import hashlib
import json
import numpy as np
from .ranking import rank


def editorial_context_hash(config):
    """Identifica premissas do manuscrito sem duplicar dados ou aprovar conclusões."""
    fields = [
        "definition",
        "consistency_limit",
        "sensitivity",
        "robot",
        "robot_cost_components",
        "eligibility",
        "algorithm_version",
    ]
    context = {key: config.get(key) for key in fields}
    return hashlib.sha256(
        json.dumps(context, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def semantic_checks(results, performance, config, matrices=None):
    r = results[-1]
    ranked = rank(r["priorities"], config["alternatives"])
    actual = {
        "leader": ranked[0]["alternative"],
        "second": ranked[1]["alternative"],
        "all_consistent": all(
            m["cr"] <= config["consistency_limit"] for x in results for m in x["matrices"]
        ),
        "cheapest": config["alternatives"][int(np.argmin(performance[0]))],
        "criteria_order": [
            config["definition"]["criteria"][i]["id"]
            for i in np.argsort(-np.asarray(r["criteria"]), kind="stable")
        ],
        "leading_indicator": config["indicators"][int(np.argmax(r["global"]))]["id"],
        "individual_leaders": [
            rank(p["priorities"], config["alternatives"])[0]["alternative"] for p in results[:-1]
        ],
        "common_alternative_matrices": all(
            np.allclose(p["local"], results[0]["local"], rtol=0, atol=1e-12) for p in results[:-1]
        ),
        "equal_participant_weights": bool(
            np.allclose(
                config.get("effective_weights", config["participant_weights"]),
                config.get("effective_weights", config["participant_weights"])[0],
            )
        ),
        "consistency_limit": config["consistency_limit"],
    }
    from .validation import eligibility

    actual["all_eligible"] = all(
        eligibility(np.asarray(performance), config.get("eligibility", {}), config["indicators"])
    )
    if matrices is not None:
        from .definition import matrix_plan

        alternatives = [
            i for i, entry in enumerate(matrix_plan(config)) if entry["kind"] == "alternatives"
        ]
        actual["common_alternative_matrices"] = all(
            np.allclose(person[k], matrices[0][k], rtol=0, atol=1e-12)
            for person in matrices[1:-1]
            for k in alternatives
        )
    warnings = [
        f"Revisão humana: afirmação {key}: esperado {value}, calculado {actual[key]}"
        for key, value in config["semantic_expectations"].items()
        if key not in {"reference_input_sha256", "reference_context_sha256"}
        and actual.get(key) != value
    ]
    # Afirmações ceteris paribus que permanecem escritas na discussão.
    from .pairwise import convert
    from .priorities import principal

    ids = [s["id"] for s in config["indicators"]]
    if len(config["alternatives"]) == 4 and all(s in ids for s in ["S11", "S21", "S31"]):

        def changed(sid, value):
            k = ids.index(sid)
            values = np.asarray(performance, dtype=float)[k].copy()
            values[3] = value
            spec = config["indicators"][k]
            local = np.array(r["local"])
            local[k] = principal(convert(values, spec["benefit"], spec["ordinal"]))[1]
            return np.array(r["global"]) @ local

        p = np.array(r["priorities"])
        lower_control = changed("S31", 90)
        checks = [
            (
                "capacidade 0,3333 inverte a liderança para o robô",
                np.argmax(changed("S21", 0.3333)) == 3,
            ),
            (
                "controle 90 amplia a vantagem química",
                lower_control[2] - lower_control[3] > p[2] - p[3] + 1e-12,
            ),
            (
                "custo 176,93 preserva prioridades",
                np.allclose(changed("S11", 176.93), p, rtol=0, atol=1e-10),
            ),
        ]
        warnings.extend(
            f"Revisão humana: afirmação de sensibilidade: {label}" for label, ok in checks if not ok
        )
    return warnings


def review_warnings(calculation, performance, config):
    """Aplica as expectativas do artigo somente ao estudo de milho."""
    if config.get("profile", "maize") != "maize":
        return []
    return semantic_checks(calculation["results"], performance, config, calculation["matrices"])

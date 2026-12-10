import hashlib
import importlib.metadata
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .config import load_config
from .excel_reader import read_excel
from .ranking import rank
from .sensitivity import (
    robot_cost,
)
from .reporting import export_tables
from .visualization import figures
from .latex_export import export_latex, semantic_checks, editorial_context_hash


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(
    input_path,
    output,
    config_path,
    mode=None,
    language="pt-BR",
    weights=None,
    formats=("csv", "json", "xlsx"),
    latex=None,
    allow_reconstructed=False,
    consistency_limit=None,
    sensitivity_points=None,
):
    snapshot = None
    if Path(input_path).suffix.lower() == ".json":
        raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
        from .definition import legacy_definition

        snapshot = raw["data"].get("definition") or legacy_definition(raw["data"]["study"])
    config = load_config(config_path, definition=snapshot)
    if consistency_limit is not None:
        if not 0 < consistency_limit < 1:
            raise ValueError("Limite RC deve estar entre zero e um")
        config["consistency_limit"] = consistency_limit
    if sensitivity_points is not None:
        if sensitivity_points < 2:
            raise ValueError("Grade deve conter ao menos dois pontos")
        config["sensitivity"]["points"] = sensitivity_points
    output = Path(output)
    scenario = None
    if Path(input_path).suffix.lower() == ".json":
        from .scenarios import decode

        scenario = decode(Path(input_path).read_text(encoding="utf-8"))
        if scenario.get("draft", False):
            raise ValueError(
                "Rascunho: conclua a coleta e calcule uma versão antes de executar o pipeline"
            )
        data = scenario["data"]
        mode = mode or scenario["mode"]
        weights = weights if weights is not None else scenario["weights"]
    else:
        mode = mode or "recorded"
        data = read_excel(input_path, config, mode)
        recorded_ids = list(
            dict.fromkeys(r["participant"] for r in data.get("judgment_records", []))
        )
        if recorded_ids and recorded_ids != config["participant_ids"]:
            raise ValueError(
                "Participantes do YAML diferem do Excel legado. Importe pela interface, conclua os novos questionários e execute o cenário JSON"
            )
    if data["reconstructed"] and not allow_reconstructed:
        raise ValueError("Entrada reconstruída; use --allow-reconstructed apenas para demonstração")
    config.update(data["study"])
    if "collection_answers" in data:
        from .definition import validate_answers

        validate_answers(config["definition"], data["collection_answers"])
    if "eligibility_limits" in data:
        config["eligibility"] = data["eligibility_limits"]
    from .validation import validate_performance

    data["performance"] = validate_performance(data["performance"], config)
    from .analysis import evaluate

    calculation = evaluate(data, config, mode, weights)
    performance = data["performance"]
    weights = weights or config["participant_weights"]
    config["effective_weights"] = weights
    results = calculation["results"]
    all_matrices = calculation["matrices"]
    comparison = calculation["comparison"]
    warnings = calculation["warnings"]
    eligible = calculation["eligible"]
    sensitivities = calculation["sensitivity"]
    people = config["participants"] + ["Grupo"]
    tables = {
        "performance": [
            {
                "indicator": s["id"],
                "unit": s["unit"],
                **{f"A{i + 1}": float(v) for i, v in enumerate(row)},
            }
            for s, row in zip(config["indicators"], performance, strict=True)
        ],
        "ranking": [
            {"participant": p, **item}
            for p, r in zip(people, results, strict=True)
            for item in rank(r["priorities"], config["alternatives"])
        ],
        "criteria_weights": [
            {"criterion": c, "weight": w}
            for c, w in zip(config["criteria"], results[-1]["criteria"], strict=True)
        ],
        "subcriteria_weights": [
            {"indicator": s["id"], "global": w, "local": w / results[-1]["criteria"][s["parent"]]}
            for i, (s, w) in enumerate(
                zip(config["indicators"], results[-1]["global"], strict=True)
            )
        ],
        "consistency": [
            {
                "participant": p,
                "matrix": k + 1,
                "eigenvalue": m["eigenvalue"],
                "ci": m["ci"],
                "cr": m["cr"],
                "by_construction": m["by_construction"],
            }
            for p, r in zip(people, results, strict=True)
            for k, m in enumerate(r["matrices"])
        ],
        "matrices": [
            {
                "participant": p,
                "matrix": k + 1,
                "row": i + 1,
                "column": j + 1,
                "value": float(a[i, j]),
            }
            for p, ms in zip(people, all_matrices, strict=True)
            for k, a in enumerate(ms)
            for i, j in np.ndindex(a.shape)
        ],
        "crossings": [
            {"criterion": s["criterion"], **c}
            for s in sensitivities["criteria"]
            for c in s["crossings"]
        ],
        "sensitivity_grid": [
            {"criterion": s["criterion"], "weight": w, "priorities": p}
            for s in sensitivities["criteria"]
            for w, p in zip(s["weights"], s["priorities"], strict=True)
        ],
        "leadership": [
            {"criterion": s["criterion"], **x}
            for s in sensitivities["criteria"]
            for x in s["leadership"]
        ],
        "participant_scenarios": sensitivities["participants"],
        "indicator_scenarios": sensitivities["indicators"],
        "robot_cost": [{"component": k, "BRL_ha": v} for k, v in robot_cost(config).items()],
        "eligibility": [
            {"alternative": a, "eligible": e, "evaluated": bool(config.get("eligibility"))}
            for a, e in zip(config["alternatives"], eligible, strict=True)
        ],
        "mode_comparison": [
            {
                "participant": p,
                "recorded_or_selected": r["priorities"],
                "computed": c,
                "max_abs_difference": float(np.max(abs(np.array(r["priorities"]) - c))),
            }
            for p, r, c in zip(people[:-1], results, comparison)
        ],
    }
    tables["eigenvectors"] = [
        {"participant": p, "matrix": k + 1, "element": i + 1, "weight": w}
        for p, r in zip(people, results, strict=True)
        for k, m in enumerate(r["matrices"])
        for i, w in enumerate(m["weights"])
    ]
    tables["triads"] = [
        {"participant": p, "matrix": k + 1, **t}
        for p, r in zip(people, results, strict=True)
        for k, m in enumerate(r["matrices"])
        for t in m["triads"]
    ]
    if data.get("judgment_records"):
        tables["judgments"] = data["judgment_records"]
    from .provenance import source_entries, review_rows

    tables["sources"] = data["sources"] if data["reconstructed"] else source_entries(data, config)
    tables["original_sources"] = data.get("sources", [])
    tables["collection_answers"] = [
        {"question": k, "answer": v} for k, v in data.get("collection_answers", {}).items()
    ]
    tables["documentary_review"] = review_rows(data)
    export_tables(tables, output / "tables", formats)
    for folder in ["reports", "metadata"]:
        (output / folder).mkdir(parents=True, exist_ok=True)
    payload = {
        "results": results,
        "sensitivity": sensitivities,
        "warnings": warnings,
        "eligible": eligible,
        "mode_comparison": tables["mode_comparison"],
        "sources": data["sources"],
        "effective_sources": tables["sources"],
        "documentary_review": tables["documentary_review"],
        "collection_answers": data.get("collection_answers", {}),
        "farm": data["farm"],
        "judgment_records": data.get("judgment_records", []),
    }
    (output / "reports/results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    figures(
        results,
        all_matrices,
        performance,
        sensitivities,
        robot_cost(config),
        config,
        output / "figures",
        language,
    )
    if latex and config.get("profile", "maize") != "maize":
        raise ValueError(
            "A exportação do artigo de milho requer o estudo original; resultados genéricos foram exportados separadamente"
        )
    if latex:
        latex = Path(latex)
        export_latex(results, performance, sensitivities, tables, config, latex)
        (latex / "figures").mkdir(exist_ok=True)
        for fig in (output / "figures").glob("*.pdf"):
            shutil.copyfile(fig, latex / "figures" / fig.name)
        semantic_alerts = semantic_checks(results, performance, config, all_matrices)
        reference_hash = config["semantic_expectations"].get("reference_input_sha256")
        context_hash = editorial_context_hash(config)
        if config["semantic_expectations"].get("reference_context_sha256") not in {
            None,
            context_hash,
        }:
            semantic_alerts.append(
                "Premissas/configuração diferentes da referência editorial: revisar metodologia, prosa e conclusões"
            )
        if reference_hash and digest(input_path) != reference_hash:
            semantic_alerts.append(
                "Fonte diferente da versão textual de referência: revisar prosa, premissas e conclusões antes de compilar o artigo regular"
            )
        (latex / "review.json").write_text(
            json.dumps(
                {
                    "blocked": bool(warnings),
                    "semantic_blocked": bool(semantic_alerts),
                    "semantic_alerts": semantic_alerts,
                    "documentary_review": tables["documentary_review"],
                    "warnings": warnings,
                    "input_hash": digest(input_path),
                    "context_hash": context_hash,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    manifest = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "dependencies": {
            p: importlib.metadata.version(p) for p in ["numpy", "matplotlib", "openpyxl", "pyyaml"]
        },
        "input_sha256": digest(input_path),
        "config_sha256": digest(config_path),
        "study_definition_hash": config["definition_hash"],
        "definition_hashes": {
            str(p.relative_to(Path(__file__).resolve().parents[2])): digest(p)
            for p in [
                Path(__file__).resolve().parents[2] / "config/excel.yaml",
                Path(__file__).resolve().parents[2] / "questionario.yaml",
                Path(__file__).resolve().parents[2] / "paper/claims.yaml",
                Path(__file__).resolve().parents[2] / "data/supplementary/prototype.yaml",
            ]
        },
        "commit": commit.stdout.strip() or None,
        "git_dirty": bool(
            subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
        ),
        "mode": mode,
        "scenario": {
            "id": scenario["id"],
            "parent_id": scenario["parent_id"],
            "source": scenario["source"],
            "changes": scenario["changes"],
        }
        if scenario
        else None,
        "language": language,
        "weights": weights,
        "algorithm_version": config["algorithm_version"],
        "effective_config": config,
        "source_hashes": {str(p.name): digest(p) for p in Path(__file__).parent.glob("*.py")},
        "warnings": warnings,
        "priorities": results[-1]["priorities"],
        "files": {
            str(p.relative_to(output)): digest(p)
            for p in output.rglob("*")
            if p.is_file() and p.name != "manifest.json"
        },
    }
    (output / "metadata/manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = (
        "# Relatório de execução\n\n"
        + "\n".join(
            f"- {x['alternative']}: {100 * x['priority']:.4f}%"
            for x in rank(results[-1]["priorities"], config["alternatives"])
        )
        + "\n\n## Alertas e limitações\n\n"
        + "\n".join("- " + w for w in warnings)
        + "\n\nAHP expressa prioridades condicionais; RC baixa não valida indicadores. Cenários de parâmetros substituem apenas a matriz afetada; são extensões complementares. Elegibilidade não exclui silenciosamente alternativas: resultados inelegíveis são diagnósticos.\n"
        + "\n## Reconciliação documental\n\n"
        + "\n".join(
            f"- {r['topic']}: {r['status']}. Responsável: {r['reviewer'] or 'não informado'}. Data: {r['date'] or 'não informada'}. Decisão: {r['decision'] or 'pendente'}. Evidência declarada: {r['evidence'] or 'não disponibilizada'}."
            for r in tables["documentary_review"]
        )
        + "\n\nRegistros de reconciliação são declarações rastreáveis, não validação experimental automática.\n"
    )
    (output / "reports/report.md").write_text(report, encoding="utf-8")
    return payload

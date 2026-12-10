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
from .pairwise import matrix, convert
from .aggregation import aggregate_hierarchy
from .priorities import synthesize
from .ranking import rank
from .validation import eligibility
from .sensitivity import (
    criteria_sensitivity,
    indicator_sensitivity,
    participant_sensitivity,
    robot_cost,
)
from .reporting import export_tables
from .visualization import figures
from .latex_export import export_latex, semantic_checks


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(
    input_path,
    output,
    config_path,
    mode="recorded",
    language="pt-BR",
    weights=None,
    formats=("csv", "json", "xlsx"),
    latex=None,
    allow_reconstructed=False,
    consistency_limit=None,
    sensitivity_points=None,
):
    config = load_config(config_path)
    if consistency_limit is not None:
        if not 0 < consistency_limit < 1:
            raise ValueError("Limite RC deve estar entre zero e um")
        config["consistency_limit"] = consistency_limit
    if sensitivity_points is not None:
        if sensitivity_points < 2:
            raise ValueError("Grade deve conter ao menos dois pontos")
        config["sensitivity"]["points"] = sensitivity_points
    output = Path(output)
    data = read_excel(input_path, config, mode)
    if data["reconstructed"] and not allow_reconstructed:
        raise ValueError("Entrada reconstruída; use --allow-reconstructed apenas para demonstração")
    config.update(data["study"])
    if "eligibility_limits" in data:
        config["eligibility"] = data["eligibility_limits"]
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
            {"alternative": a, "eligible": e}
            for a, e in zip(config["alternatives"], eligible, strict=True)
        ],
        "mode_comparison": [
            {
                "participant": p,
                "recorded_or_selected": r["priorities"],
                "computed": c,
                "max_abs_difference": float(np.max(abs(np.array(r["priorities"]) - c))),
            }
            for p, r, c in zip(people[:3], results, comparison)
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
    tables["sources"] = data["sources"]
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
    if latex:
        latex = Path(latex)
        export_latex(results, performance, sensitivities, tables, config, latex)
        (latex / "figures").mkdir(exist_ok=True)
        for fig in (output / "figures").glob("*.pdf"):
            shutil.copyfile(fig, latex / "figures" / fig.name)
        (latex / "review.json").write_text(
            json.dumps(
                {
                    "blocked": bool(warnings),
                    "semantic_blocked": bool(semantic_checks(results, performance, config)),
                    "warnings": warnings,
                    "input_hash": digest(input_path),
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
        "definition_hashes": {
            str(p.relative_to(Path(__file__).resolve().parents[2])): digest(p)
            for p in [
                Path(__file__).resolve().parents[2] / "config/model.yaml",
                Path(__file__).resolve().parents[2] / "paper/claims.yaml",
                Path(__file__).resolve().parents[2] / "data/supplementary/prototype.yaml",
            ]
        },
        "commit": commit.stdout.strip() or None,
        "git_dirty": bool(
            subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
        ),
        "mode": mode,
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
    )
    (output / "reports/report.md").write_text(report, encoding="utf-8")
    return payload

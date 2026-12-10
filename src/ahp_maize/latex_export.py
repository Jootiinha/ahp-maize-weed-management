"""Exportação de números e tabelas para LaTeX; regras editoriais ficam em editorial."""

from .ranking import rank

# Compatibility for existing callers; editorial rules live outside the exporter.
from .editorial import semantic_checks as semantic_checks
from .editorial import editorial_context_hash as editorial_context_hash


def escape(text):
    return (
        str(text)
        .replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("#", r"\#")
        .replace("$", r"\$")
    )


def export_latex(results, performance, sensitivities, tables, config, target):
    target.mkdir(parents=True, exist_ok=True)
    (target / "tables").mkdir(exist_ok=True)
    if not tables.get("documentary_review"):
        (target / "tables/documentary_review.tex").write_text(
            "Nenhuma divergência documental identificada automaticamente nesta entrada.\n",
            encoding="utf-8",
        )
    r = results[-1]
    commands = {}
    for lang in ["PT", "EN"]:

        def fmt(v):
            s = f"{v:.4f}"
            return s.replace(".", ",") if lang == "PT" else s

        for i, name in enumerate(["Manual", "Mechanical", "Chemical", "Robot"]):
            commands[name + "Priority" + lang] = fmt(r["priorities"][i] * 100)
            commands[name + "Position" + lang] = str(
                1 + sum(x > r["priorities"][i] + 1e-12 for x in r["priorities"])
            )
            for p, person in enumerate(["Joao", "Henrique", "Luiz"]):
                commands[person + name + "Priority" + lang] = fmt(results[p]["priorities"][i] * 100)
        for k in range(4):
            commands["Criterion" + chr(65 + k) + "Weight" + lang] = fmt(r["criteria"][k] * 100)
        for k in range(7):
            commands["Indicator" + chr(65 + k) + "Weight" + lang] = fmt(r["global"][k] * 100)
        ranked = rank(r["priorities"], config["alternatives"])
        commands["Leader" + lang] = escape(ranked[0]["alternative"])
        commands["PriorityGap" + lang] = fmt((ranked[0]["priority"] - ranked[1]["priority"]) * 100)
        commands["MaxConsistencyRatio" + lang] = fmt(
            max(m["cr"] for x in results for m in x["matrices"]) * 100
        )
        commands["RobotCost" + lang] = fmt(performance[0, 3])
        commands["RobotSavings" + lang] = fmt((1 - performance[0, 3] / performance[0, 0]) * 100)
    commands["TotalMatrices"] = str(sum(len(x["matrices"]) for x in results))
    commands["ConsistentMatrices"] = str(
        sum(m["cr"] <= config["consistency_limit"] for x in results for m in x["matrices"])
    )
    for i, name in [(3, "RobotControl"), (4, "RobotDamage"), (1, "RobotCapacity")]:
        commands[name] = str(performance[i, 3]).replace(".", ",")
    from .sensitivity import robot_cost

    costs = robot_cost(config)
    for key, value in costs.items():
        commands["Robot" + key.title() + "Cost"] = f"{value:.4f}".replace(".", ",")
    commands["RobotTotalComposedCost"] = f"{sum(costs.values()):.4f}".replace(".", ",")
    commands["RobotFieldTime"] = str(config["robot"]["field_h_ha"])
    (target / "results.tex").write_text(
        "% Generated. Do not edit.\n"
        + "\n".join("\\newcommand{\\" + k + "}{" + v + "}" for k, v in commands.items())
        + "\n",
        encoding="utf-8",
    )
    for name, rows in tables.items():
        if not rows or name in {
            "matrices",
            "sensitivity_grid",
            "eigenvectors",
            "triads",
            "sources",
            "judgments",
            "original_sources",
            "collection_answers",
        }:
            continue
        if name == "documentary_review":
            rows = [
                {
                    "Tema": r["topic"],
                    "Estado": "Pendente" if r["status"] == "pending" else "Registrada",
                    "Responsável": r["reviewer"] or "--",
                }
                for r in rows
            ]
        if name == "ranking":
            rows = [
                {
                    "Alternativa": label,
                    **{
                        person: results[j]["priorities"][i] * 100
                        for j, person in enumerate(config["participants"] + ["Grupo"])
                    },
                }
                for i, label in enumerate(config["alternatives"])
            ]
        if name == "consistency":
            labels = ["Critérios", "Operacional", "Agronômico", "Ambiental"] + [
                x["name"] for x in config["indicators"]
            ]
            rows = [
                {
                    "Matriz": label,
                    **{
                        person: (
                            "--"
                            if results[j]["matrices"][i]["by_construction"]
                            else results[j]["matrices"][i]["cr"] * 100
                        )
                        for j, person in enumerate(config["participants"] + ["Grupo"])
                    },
                }
                for i, label in enumerate(labels)
            ]
        if name == "subcriteria_weights":
            rows = [
                {
                    "Indicador": config["indicators"][i]["name"],
                    "Peso": r["global"][i] * 100,
                    **{f"A{j + 1}": r["local"][i][j] * 100 for j in range(4)},
                }
                for i in range(7)
            ]
        if name == "indicator_scenarios":
            rows = [
                {
                    "indicator": x["indicator"],
                    "value": x["value"],
                    "Química (%)": x["priorities"][2] * 100,
                    "Robô (%)": x["priorities"][3] * 100,
                }
                for x in rows
                if x["indicator"] in {"S11", "S21", "S31"} and x["alternative"] == 3
            ]
        if name == "leadership":
            rows = [
                {
                    "Critério": config["criteria"][x["criterion"]],
                    "Início": x["start"],
                    "Fim": x["end"],
                    "Líder": config["alternatives"][x["leader"]],
                }
                for x in rows
            ]
        if name in {"participant_scenarios", "mode_comparison", "crossings"}:
            continue
        headers = list(rows[0])
        body = []
        for row in rows:
            body.append(
                " & ".join(
                    escape(
                        f"{row[k]:.6g}".replace(".", ",") if isinstance(row[k], float) else row[k]
                    )
                    for k in headers
                )
                + r" \\"
            )
        tex = (
            r"\resizebox{\columnwidth}{!}{\begin{tabular}{"
            + "l" * len(headers)
            + "}\\toprule\n"
            + " & ".join(escape(h) for h in headers)
            + r" \\ \midrule"
            + "\n"
            + "\n".join(body)
            + "\n"
            + r"\bottomrule\end{tabular}}"
            + "\n"
        )
        (target / "tables" / f"{name}.tex").write_text(tex, encoding="utf-8")

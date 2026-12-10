import numpy as np
import csv
import json
from pathlib import Path
from openpyxl import Workbook


def export_tables(tables, output, formats):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if "json" in formats:
        (output / "tables.json").write_text(
            json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    book = Workbook()
    book.remove(book.active)
    for name, rows in tables.items():
        if not rows:
            continue
        headers = list(rows[0])
        clean = [
            [
                json.dumps(r[k], ensure_ascii=False) if isinstance(r[k], (list, dict)) else r[k]
                for k in headers
            ]
            for r in rows
        ]
        if "csv" in formats:
            with (output / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(headers)
                writer.writerows(clean)
        ws = book.create_sheet(name[:31])
        ws.append(headers)
        for row in clean:
            ws.append(row)
    if "xlsx" in formats:
        book.save(output / "results.xlsx")


def build_tables(data, calculation, config):
    """Constrói tabelas de análise sem gravar arquivos ou recalcular resultados."""
    from .ranking import rank
    from .sensitivity import robot_cost

    results = calculation["results"]
    all_matrices = calculation["matrices"]
    performance = data["performance"]
    sensitivities = calculation["sensitivity"]
    eligible = calculation["eligible"]
    comparison = calculation["comparison"]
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
    return tables

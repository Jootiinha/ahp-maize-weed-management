"""Leitor de contrato explícito. Planilhas desconhecidas exigem mapeamento revisado."""

import json
from pathlib import Path
from openpyxl import load_workbook
from .validation import number, saaty, validate_performance


def read_collection_answers(book, definition):
    """Mapeamento declarativo da caracterização, compartilhado entre CLI e interface."""
    from .definition import validate_answers

    answers = {}
    for question in definition.get("questions", []):
        source = question.get("excel")
        if not source:
            continue
        value = book[source["sheet"]][source["cell"]].value
        if value is not None and question["type"] == "text":
            value = str(value)
        elif value is not None and question["type"] == "number":
            value = number(value, question["id"])
        elif value is not None and question["type"] == "boolean" and not isinstance(value, bool):
            if str(value).strip().casefold() not in {"sim", "não", "nao"}:
                raise ValueError(f"Resposta sim/não inválida: {question['id']}")
            value = str(value).strip().casefold() == "sim"
        answers[question["id"]] = value
    validate_answers(definition, answers, complete=False)
    return answers


def read_excel(path, config, mode="recorded"):
    path = Path(path)
    if path.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError("Entrada deve ser XLSX/XLSM")
    values = load_workbook(path, data_only=True, read_only=True)
    formulas = load_workbook(path, data_only=False, read_only=True)
    try:
        for ws in formulas:
            for row in ws:
                for cell in row:
                    if cell.data_type == "f" and values[ws.title][cell.coordinate].value is None:
                        raise ValueError(f"Fórmula sem cache: {ws.title}!{cell.coordinate}")
        names = config["schema"]["sheets"]
        required = [names["farm"], names["performance"], *names["participants"]]
        if any(n not in values.sheetnames for n in required):
            raise ValueError(f"Abas obrigatórias: {required}")

        if values[names["performance"]]["A2"].value == "Dados das opções":
            from .native_excel import read_native

            return read_native(values, config, mode)

        def records(sheet, required_headers):
            rows = list(values[sheet].values)
            headers = list(rows[0])
            if len(headers) != len(set(headers)) or any(h not in headers for h in required_headers):
                raise ValueError(
                    f"Cabeçalhos incompatíveis em {sheet}; requerido {required_headers}. Mapear planilha real."
                )
            return [
                dict(zip(headers, row, strict=True))
                for row in rows[1:]
                if any(x is not None for x in row)
            ]

        metadata = records(names["farm"], ["campo", "valor"])
        performance = records(
            names["performance"],
            ["indicador", "unidade", "A1", "A2", "A3", "A4", "fonte", "observacao"],
        )
        index = {}
        for row in performance:
            if row["indicador"] in index:
                raise ValueError("Indicador duplicado")
            index[row["indicador"]] = row
        data = []
        for spec in config["indicators"]:
            if spec["id"] not in index:
                raise ValueError(f"Indicador ausente: {spec['id']}")
            row = index[spec["id"]]
            if row["unidade"] != spec["unit"] or not row["fonte"]:
                raise ValueError(f"Unidade incompatível ou fonte vazia: {spec['id']}")
            data.append([number(row[f"A{i}"], spec["id"]) for i in range(1, 5)])
        judgments = []
        for sheet in names["participants"]:
            rows = records(sheet, ["questao", "razao_A_B", "justificativa"])
            by_question = {}
            for row in rows:
                q = row["questao"]
                if q in by_question:
                    raise ValueError(f"Comparação duplicada: {sheet}/{q}")
                by_question[q] = saaty(row["razao_A_B"])
            count = 51 if mode == "recorded" else 9
            if any(f"Q{i:02d}" not in by_question for i in range(1, count + 1)):
                raise ValueError(f"Comparação ausente em {sheet}; esperado Q01–Q{count:02d}")
            judgments.append([by_question[f"Q{i:02d}"] for i in range(1, count + 1)])

        demo = any(
            r.get("campo") == "provenance" and r.get("valor") == "reconstructed" for r in metadata
        )
        if not demo:
            raise ValueError(
                "Contrato normalizado reservado às fixtures reconstruídas; use a planilha do estudo"
            )
        return {
            "study": json.loads(
                next(r["valor"] for r in metadata if r["campo"] == "study_metadata")
            ),
            "performance": validate_performance(data, config),
            "judgments": judgments,
            "farm": metadata,
            "sources": performance,
            "reconstructed": any(
                r.get("campo") == "provenance" and r.get("valor") == "reconstructed"
                for r in metadata
            ),
        }
    finally:
        values.close()
        formulas.close()

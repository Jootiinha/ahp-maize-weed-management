"""Questionário gerado pela definição versionada, sem quantidades fixas."""

from .validation import number, saaty


def question_rows(document, participant, ratios=None, reasons=None):
    from .scenarios import configuration

    config = configuration(document)
    specs = config["question_specs"]
    source_id = config["participant_ids"][participant]
    source_ids = list(
        dict.fromkeys(r["participant"] for r in document["data"].get("judgment_records", []))
    )
    aliases = document["data"].get("participant_record_ids", {})
    if source_id in aliases:
        source_id = aliases[source_id]
    elif (
        "definition" not in document["data"]
        and source_id not in source_ids
        and participant < len(source_ids)
    ):
        source_id = source_ids[participant]
    records = {
        r["question"]: r
        for r in document["data"].get("judgment_records", [])
        if r["participant"] == source_id
    }
    values = ratios if ratios is not None else document["data"]["judgments"][participant]
    if len(values) != len(specs):
        raise ValueError(f"Questionário incompleto: são necessárias {len(specs)} comparações")
    rows = []
    for spec, ratio in zip(specs, values, strict=True):
        record = records.get(spec["id"], {})
        rows.append(
            {
                "Questão": spec["id"],
                "Grupo": spec["group"],
                "Opção A": record.get("left", spec["left"]),
                "Opção B": record.get("right", spec["right"]),
                "Escolha": None
                if ratio is None
                else ("Igual" if ratio == 1 else ("A" if ratio > 1 else "B")),
                "Intensidade": None if ratio is None else int(round(max(ratio, 1 / ratio))),
                "Justificativa": (reasons or {}).get(spec["id"], record.get("reason", "")),
            }
        )
    return rows


def parse_questions(rows, specs=None, allow_incomplete=False):
    if specs is None:
        from .config import load_config

        specs = load_config()["question_specs"]
    ids = [s["id"] for s in specs]
    if len(rows) != len(ids) or [r["Questão"] for r in rows] != ids:
        span = f"{ids[0]}–{ids[-1]}" if ids else "sem comparações"
        raise ValueError(f"O questionário deve conter {span}, sem omissões ou duplicações")
    ratios = []
    reasons = {}
    for row in rows:
        choice = row["Escolha"]
        raw = row["Intensidade"]
        reasons[row["Questão"]] = str(row.get("Justificativa", "")).strip()
        if allow_incomplete and (choice is None or raw is None):
            ratios.append(None)
            continue
        force = number(raw, row["Questão"])
        if force not in range(1, 10):
            raise ValueError(f"{row['Questão']}: intensidade deve ser um inteiro de 1 a 9")
        if choice == "Igual":
            if force != 1:
                raise ValueError(f"{row['Questão']}: escolha Igual exige intensidade 1")
            ratio = 1.0
        elif choice in ["A", "B"] and force != 1:
            ratio = force if choice == "A" else 1 / force
        else:
            raise ValueError(f"{row['Questão']}: selecione A/B com intensidade 2–9 ou Igual com 1")
        ratios.append(saaty(ratio))
    return ratios, reasons

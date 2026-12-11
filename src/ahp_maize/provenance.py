"""Origem dos indicadores e reconciliação documental, sem alterar fontes primárias."""

from datetime import date


FIELDS = ("classification", "source", "notes", "reference_date", "evidence")


def source_key(config, alternative, indicator):
    return f"{config['definition']['alternatives'][alternative]['id']}/{indicator}"


def source_entries(data, config):
    """Sobrepõe declarações da coleta; os registros originais permanecem em data.sources."""
    original = {
        (s["alternative"], s["indicator"]): s
        for s in data.get("sources", [])
        if "alternative" in s and "indicator" in s
    }
    supplied = data.get("indicator_provenance", {})
    entries = []
    for a in range(len(config["alternatives"])):
        for i, indicator in enumerate(config["indicators"]):
            key = source_key(config, a, indicator["id"])
            record = original.get((a, indicator["id"]), {})
            fields = {f: str(record.get(f, "") or "") for f in FIELDS}
            fields.update(supplied.get(key, {}))
            entries.append(
                dict(
                    key=key,
                    alternative=a,
                    indicator=indicator["id"],
                    value=data["performance"][i][a],
                    cell=record.get("cell", ""),
                    classification_cell=record.get("classification_cell", ""),
                    value_status="scenario"
                    if record and record.get("value") != data["performance"][i][a]
                    else "collected",
                    original_value=record.get("value"),
                    **fields,
                )
            )
    return entries


def validate_provenance(data, config, complete=False):
    overrides = data.get("indicator_provenance", {})
    keys = {
        source_key(config, a, s["id"])
        for a in range(len(config["alternatives"]))
        for s in config["indicators"]
    }
    if not isinstance(overrides, dict) or set(overrides) - keys:
        raise ValueError("Fonte vinculada a alternativa/indicador desconhecido")
    for key, record in overrides.items():
        if (
            not isinstance(record, dict)
            or set(record) - set(FIELDS)
            or any(not isinstance(v, str) for v in record.values())
        ):
            raise ValueError(f"Registro de fonte inválido: {key}")
    policy = config.get("provenance", {})
    options = policy.get("classifications", [])
    for entry in source_entries(data, config):
        if options and entry["classification"] and entry["classification"] not in options:
            location = entry["key"]
            if "classification" not in overrides.get(entry["key"], {}):
                cell = entry["classification_cell"] or entry["cell"].replace("!C", "!D", 1)
                if cell:
                    location = f"{cell} ({location})"
            raise ValueError(
                f"Classificação inválida em {location}: {entry['classification']!r}. "
                f"Opções aceitas: {', '.join(options)}"
            )
        if complete and policy.get("required"):
            for field in ["classification", "source", "notes"]:
                if not entry[field].strip():
                    raise ValueError(f"Origem obrigatória ({field}): {entry['key']}")


def documentary_issues(data):
    """Somente conflitos identificáveis nos registros disponíveis, sem criar evidência."""
    issues = []
    for name in dict.fromkeys(r["participant"] for r in data.get("judgment_records", [])):
        if any(f"{name}!B3" in w for w in data.get("warnings", [])):
            issues.append(
                dict(
                    id=f"judgments-{name}",
                    topic=f"Julgamentos de {name}",
                    source_location=f"{name}!B3",
                    source_statement="Q10–Q51 são simulação, não respostas individuais coletadas.",
                    researcher_statement="O pesquisador relata validação pessoal posterior dos julgamentos.",
                )
            )
    for s in data.get("sources", []):
        if (
            s.get("alternative") == 3
            and s.get("indicator") in {"S31", "S32"}
            and "hipótese" in str(s.get("classification", "")).casefold()
        ):
            issues.append(
                dict(
                    id=f"robot-{s['indicator']}",
                    topic=f"Robô / {s['indicator']}",
                    source_location=s.get("cell", "").replace("!C", "!D", 1),
                    source_statement=s["classification"],
                    researcher_statement="O pesquisador informa observação de campo, sem protocolo ou registros brutos disponibilizados.",
                )
            )
    return issues


def validate_reviews(data):
    issues = {i["id"] for i in documentary_issues(data)}
    reviews = data.get("documentary_reviews", {})
    if not isinstance(reviews, dict) or set(reviews) - issues:
        raise ValueError("Revisão documental sem pendência correspondente")
    allowed = {"status", "decision", "reviewer", "date", "evidence", "notes"}
    for identifier, record in reviews.items():
        if (
            not isinstance(record, dict)
            or set(record) - allowed
            or any(not isinstance(v, str) for v in record.values())
        ):
            raise ValueError("Registro de reconciliação inválido")
        if record.get("status", "pending") not in {"pending", "documented"}:
            raise ValueError("Estado de reconciliação inválido")
        if record.get("status") == "documented":
            if any(
                not record.get(f, "").strip() for f in ["decision", "reviewer", "date", "evidence"]
            ):
                raise ValueError(
                    f"Reconciliação exige decisão, responsável, data e evidência: {identifier}"
                )
            try:
                date.fromisoformat(record["date"])
            except ValueError as exc:
                raise ValueError("Data de reconciliação deve usar AAAA-MM-DD") from exc
            if date.fromisoformat(record["date"]) > date.today():
                raise ValueError("Reconciliação não pode ter data futura")


def review_rows(data):
    reviews = data.get("documentary_reviews", {})
    return [
        dict(
            issue,
            **{
                k: reviews.get(issue["id"], {}).get(k, "pending" if k == "status" else "")
                for k in ["status", "decision", "reviewer", "date", "evidence", "notes"]
            },
        )
        for issue in documentary_issues(data)
    ]


def documentary_warnings(data):
    return [
        f"Reconciliação documental {'pendente' if r['status'] == 'pending' else 'registrada (não comprova validação experimental)'}: {r['topic']}"
        for r in review_rows(data)
    ]

"""Cenários independentes do Excel, versionados em JSON e calculados pelo motor comum."""

import copy
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .config import ROOT, load_config
from .excel_reader import read_excel
from .analysis import evaluate, validate_inputs
from .editorial import review_warnings
from .validation import validate_performance, number
from .provenance import validate_provenance, validate_reviews

SCHEMA_VERSION = 1


def jsonable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def encode(document):
    return json.dumps(document, ensure_ascii=False, indent=2, default=jsonable, allow_nan=False)


def import_workbook(path):
    config = load_config()
    data = read_excel(path, config, "recorded")
    requested_definition = copy.deepcopy(config["definition"])
    imported_definition = copy.deepcopy(requested_definition)
    source_ids = list(dict.fromkeys(r["participant"] for r in data.get("judgment_records", [])))
    if len(source_ids) == len(data["judgments"]):
        imported_definition["participants"] = [
            {
                "id": pid,
                "label": data["study"]["participants"][i],
                "weight": data["study"]["participant_weights"][i],
            }
            for i, pid in enumerate(source_ids)
        ]
    data["definition"] = imported_definition
    answers = data.get("collection_answers", {})
    from .definition import validate_answers

    validate_answers(config["definition"], answers, complete=False)
    data["collection_answers"] = answers
    document = json.loads(
        encode(
            {
                "schema_version": SCHEMA_VERSION,
                "id": str(uuid.uuid4()),
                "parent_id": None,
                "name": "Referência importada",
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "reason": "Importação da fonte original",
                "mode": "recorded",
                "data": data,
                "weights": data["study"]["participant_weights"],
                "changes": [],
                "history": [],
                "source": {
                    "filename": Path(path).name,
                    "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                },
            }
        )
    )

    try:
        validate_answers(imported_definition, answers)
    except ValueError:
        document["draft"] = True

    def roster(definition):
        return [(p["id"], p["label"], p.get("weight", 1)) for p in definition["participants"]]

    if roster(requested_definition) != roster(imported_definition):
        return update_participants(
            document,
            requested_definition,
            "Aplicação dos participantes definidos no YAML durante a importação",
        )
    return document


def configuration(document):
    from .definition import legacy_definition

    study = document["data"]["study"]
    definition = document["data"].get("definition") or legacy_definition(study)
    config = load_config(definition=definition)
    for field in [
        "participants",
        "participant_weights",
        "criteria",
        "alternatives",
        "indicators",
        "profile",
        "eligibility",
        "robot",
        "robot_cost_components",
    ]:
        if field in study:
            config[field] = copy.deepcopy(study[field])
    return config


def validate_complete(document):
    """Valida uma coleta completa sem calcular autovetores ou sensibilidades."""
    if document.get("draft", False):
        raise ValueError("Rascunho: conclua a coleta e calcule uma versão antes de usar resultados")
    config = configuration(document)
    from .definition import validate_answers

    validate_answers(config["definition"], document["data"].get("collection_answers", {}))
    validate_provenance(document["data"], config, complete=True)
    validate_inputs(document["data"], config, document["mode"], document["weights"])
    return config


def calculate(document):
    config = validate_complete(document)
    result = evaluate(document["data"], config, document["mode"], document["weights"])
    config["effective_weights"] = document["weights"]
    result["warnings"] = (
        review_warnings(result, document["data"]["performance"], config) + result["warnings"]
    )
    return result


def decode(text):
    try:
        doc = json.loads(text)
        if not isinstance(doc, dict) or doc["schema_version"] != SCHEMA_VERSION:
            raise ValueError("Versão de cenário não suportada")
        uuid.UUID(doc["id"])
        if doc["parent_id"]:
            uuid.UUID(doc["parent_id"])
        for field in ["name", "created_utc", "reason"]:
            if not isinstance(doc[field], str) or not doc[field].strip():
                raise ValueError(f"Campo de cenário inválido: {field}")
        source = doc["source"]
        if not isinstance(source["filename"], str) or not source["filename"]:
            raise ValueError("Origem do cenário inválida")
        if (
            not isinstance(source["sha256"], str)
            or len(source["sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in source["sha256"])
        ):
            raise ValueError("Hash de origem inválido")
        if not isinstance(doc["changes"], list) or not isinstance(doc.get("history", []), list):
            raise ValueError("Histórico de cenário inválido")
        config = configuration(doc)
        validate_provenance(doc["data"], config, complete=not doc.get("draft", False))
        validate_reviews(doc["data"])
        for field, count in [
            ("participants", len(config["definition"]["participants"])),
            ("alternatives", len(config["definition"]["alternatives"])),
        ]:
            labels = config[field]
            if (
                not isinstance(labels, list)
                or len(labels) != count
                or any(not isinstance(label, str) or not label.strip() for label in labels)
                or len(set(labels)) != count
            ):
                raise ValueError("Nomes ou dimensão do estudo incompatíveis")
        model = load_config(definition=config["definition"])
        for spec, expected in zip(config["indicators"], model["indicators"], strict=True):
            for key in ["id", "unit", "parent", "ordinal"]:
                if spec[key] != expected[key]:
                    raise ValueError("Hierarquia/unidade incompatível com o método")
        limits = config["eligibility"]
        if not all(0 <= number(v) <= 100 for v in limits.values()):
            raise ValueError("Limites agronômicos devem estar entre 0 e 100")
        from .definition import validate_answers

        validate_answers(
            config["definition"],
            doc["data"].get("collection_answers", {}),
            complete=not doc.get("draft", False),
        )
        if doc.get("draft", False):
            from .validation import saaty

            if len(doc["data"]["judgments"]) != len(config["participants"]):
                raise ValueError("Participantes incompatíveis")
            for values in doc["data"]["judgments"]:
                if len(values) != len(config["question_specs"]):
                    raise ValueError("Comparações ausentes")
                for v in values:
                    if v is not None:
                        saaty(v)
            shape = doc["data"]["performance"]
            if len(shape) != len(config["indicators"]) or any(
                len(row) != len(config["alternatives"]) for row in shape
            ):
                raise ValueError("Dimensões de desempenho incompatíveis")
            for row in shape:
                for v in row:
                    if v is not None:
                        number(v)
        else:
            validate_complete(doc)
        return doc
    except (KeyError, TypeError, json.JSONDecodeError, AttributeError) as exc:
        raise ValueError("Arquivo de cenário incompleto ou inválido") from exc


def revise(
    base,
    performance,
    judgments,
    weights,
    limits,
    mode,
    name,
    reason,
    question_reasons=None,
    collection_answers=None,
    provenance=None,
    documentary_reviews=None,
):
    config = configuration(base)
    performance = validate_performance(performance, config).tolist()
    if not name.strip() or not reason.strip():
        raise ValueError("Informe nome e motivo do cenário")
    if not all(0 <= number(v) <= 100 for v in limits.values()):
        raise ValueError("Limites devem estar entre 0 e 100")
    doc = copy.deepcopy(base)
    doc.update(
        id=str(uuid.uuid4()),
        parent_id=base["id"],
        name=name.strip(),
        reason=reason.strip(),
        created_utc=datetime.now(timezone.utc).isoformat(),
        mode=mode,
        weights=weights,
    )
    doc["history"] = copy.deepcopy(base.get("history", [])) + [
        {
            key: copy.deepcopy(base[key])
            for key in ["id", "parent_id", "name", "created_utc", "reason", "changes"]
        }
    ]
    changes = []
    for i, spec in enumerate(config["indicators"]):
        for j, label in enumerate(config["alternatives"]):
            old = base["data"]["performance"][i][j]
            new = performance[i][j]
            if old != new:
                changes.append({"field": f"{spec['id']}/{label}", "before": old, "after": new})
    if mode == "recorded" and changes and not base.get("draft", False):
        raise ValueError(
            "Indicadores alterados requerem modo computed; recorded preserva julgamentos das alternativas"
        )
    from .definition import matrix_plan

    boundary = next(m["start"] for m in matrix_plan(config) if m["kind"] == "alternatives")
    if mode == "computed" and any(
        q[boundary:] != original[boundary:]
        for q, original in zip(judgments, base["data"]["judgments"], strict=True)
    ):
        raise ValueError(
            "Comparações das alternativas são recalculadas; para usar suas respostas, escolha julgamentos registrados"
        )
    for field, old, new in [
        ("mode", base["mode"], mode),
        ("weights", base["weights"], weights),
        ("judgments", base["data"]["judgments"], judgments),
        ("eligibility", config["eligibility"], limits),
    ]:
        if old != new:
            changes.append({"field": field, "before": old, "after": new})
    if question_reasons is not None:
        from .questionnaire import question_rows

        old_reasons = {}
        for index, submitted_reasons in question_reasons.items():
            previous = {
                r["Questão"]: r["Justificativa"]
                for r in question_rows(
                    base, int(index), reasons=base.get("question_reasons", {}).get(index, {})
                )
            }
            old_reasons[index] = {q: previous[q] for q in submitted_reasons}
        if old_reasons != question_reasons:
            changes.append(
                {"field": "question_reasons", "before": old_reasons, "after": question_reasons}
            )
        doc["question_reasons"] = copy.deepcopy(question_reasons)
    if collection_answers is not None:
        from .definition import validate_answers

        validate_answers(config["definition"], collection_answers)
        old_answers = base["data"].get("collection_answers", {})
        if old_answers != collection_answers:
            changes.append(
                {"field": "collection_answers", "before": old_answers, "after": collection_answers}
            )
        doc["data"]["collection_answers"] = copy.deepcopy(collection_answers)
    doc["changes"] = changes
    for field, supplied in [
        ("indicator_provenance", provenance),
        ("documentary_reviews", documentary_reviews),
    ]:
        if supplied is not None:
            if base["data"].get(field, {}) != supplied:
                changes.append(
                    {"field": field, "before": base["data"].get(field, {}), "after": supplied}
                )
            doc["data"][field] = copy.deepcopy(supplied)
    doc["data"]["performance"] = performance
    doc["data"]["judgments"] = judgments
    doc["data"]["study"]["eligibility"] = limits
    doc["data"]["eligibility_limits"] = limits
    # Fontes originais continuam como referência, explicitamente separadas das intervenções.
    if changes:
        doc["data"]["warnings"] = list(
            dict.fromkeys(
                base["data"].get("warnings", [])
                + [
                    "Cenário simulado: intervenções documentadas no histórico, não são novas medições nem validações dos participantes."
                ]
            )
        )
    doc["draft"] = False
    validate_complete(doc)
    return doc


def save(document, directory=ROOT / "data/scenarios"):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    doc = decode(encode(document))
    path = directory / f"{doc['id']}.json"
    content = encode(doc)
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError:
        if json.loads(path.read_text(encoding="utf-8")) != doc:
            raise ValueError(
                "Revisão já existe com conteúdo diferente; crie outra versão"
            ) from None
    return path


def read_saved(directory=ROOT / "data/scenarios"):
    return sorted(Path(directory).glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)


def new_study(definition, source_name="questionario.yaml"):
    """Cria coleta vazia: nenhuma resposta ou medição é inventada."""
    from .definition import compile_definition

    model = compile_definition(definition)
    model["profile"] = "generic"
    count = len(model["question_specs"])
    data = {
        "definition": copy.deepcopy(definition),
        "study": {
            k: copy.deepcopy(model[k])
            for k in [
                "participants",
                "participant_weights",
                "criteria",
                "alternatives",
                "indicators",
                "profile",
                "eligibility",
            ]
        },
        "performance": [[None] * len(model["alternatives"]) for _ in model["indicators"]],
        "judgments": [[None] * count for _ in model["participants"]],
        "farm": [],
        "sources": [],
        "reconstructed": False,
        "warnings": [],
        "judgment_records": [],
        "collection_answers": {},
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "id": str(uuid.uuid4()),
        "parent_id": None,
        "name": definition["title"],
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "reason": "Novo estudo a partir de definição declarativa",
        "mode": "recorded",
        "source": {
            "filename": Path(source_name).name,
            "kind": "definition",
            "sha256": model["definition_hash"],
        },
        "data": data,
        "weights": model["participant_weights"],
        "changes": [],
        "history": [],
        "draft": True,
    }


def calculation_ready(document):
    try:
        validate_complete(document)
        return True
    except (ValueError, TypeError):
        return False


def draft_revision(
    base, judgments, answers, reasons, performance=None, provenance=None, documentary_reviews=None
):
    """Registra coleta parcial sem apresentar resultados científicos incompletos."""
    from .definition import validate_answers

    config = configuration(base)
    validate_answers(config["definition"], answers, complete=False)
    doc = copy.deepcopy(base)
    doc.update(
        id=str(uuid.uuid4()),
        parent_id=base["id"],
        created_utc=datetime.now(timezone.utc).isoformat(),
        reason="Coleta parcial salva",
        draft=True,
    )
    doc["data"]["judgments"] = copy.deepcopy(judgments)
    if performance is not None:
        doc["data"]["performance"] = copy.deepcopy(performance)
    doc["data"]["collection_answers"] = copy.deepcopy(answers)
    doc["question_reasons"] = copy.deepcopy(reasons)
    for field, supplied in [
        ("indicator_provenance", provenance),
        ("documentary_reviews", documentary_reviews),
    ]:
        if supplied is not None:
            doc["data"][field] = copy.deepcopy(supplied)
    doc["changes"] = [
        {"field": "collection_draft", "before": base["id"], "after": "coleta parcial"}
    ]
    for field in ["indicator_provenance", "documentary_reviews"]:
        if doc["data"].get(field, {}) != base["data"].get(field, {}):
            doc["changes"].append(
                {
                    "field": field,
                    "before": copy.deepcopy(base["data"].get(field, {})),
                    "after": copy.deepcopy(doc["data"].get(field, {})),
                }
            )
    doc["history"] = copy.deepcopy(base.get("history", [])) + [
        {
            key: copy.deepcopy(base[key])
            for key in ["id", "parent_id", "name", "created_utc", "reason", "changes"]
        }
    ]
    return decode(encode(doc))


def update_collection_definition(base, definition, reason):
    """Adota perguntas/fontes/regras explicitamente, sem reinterpretar comparações antigas."""
    from .definition import compile_definition, validate_answers, definition_hash

    if not reason.strip():
        raise ValueError("Informe o motivo da atualização da coleta")
    previous = configuration(base)
    target = compile_definition(definition)
    if [s["key"] for s in previous["question_specs"]] != [
        s["key"] for s in target["question_specs"]
    ] or previous["indicators"] != target["indicators"]:
        # Rótulos importados podem diferir; comparar contratos quantitativos abaixo.
        for old, new in zip(previous["indicators"], target["indicators"], strict=True):
            if any(old[k] != new[k] for k in ["id", "unit", "benefit", "ordinal", "parent"]):
                raise ValueError("Hierarquia diferente; inicie outro estudo")
        if [s["key"] for s in previous["question_specs"]] != [
            s["key"] for s in target["question_specs"]
        ]:
            raise ValueError("Comparações diferentes; inicie outro estudo")
    updated = copy.deepcopy(previous["definition"])
    for field in ["questions", "eligibility", "provenance"]:
        if field in definition:
            updated[field] = copy.deepcopy(definition[field])
        else:
            updated.pop(field, None)
    doc = draft_revision(
        base,
        base["data"]["judgments"],
        base["data"].get("collection_answers", {}),
        base.get("question_reasons", {}),
    )
    doc["data"]["definition"] = updated
    limits = previous.get("eligibility") or target["eligibility"]
    doc["data"]["study"]["eligibility"] = copy.deepcopy(limits)
    doc["data"]["eligibility_limits"] = copy.deepcopy(limits)
    # Recupera campos já importados; nenhum valor ausente recebe preenchimento fictício.
    farm = {r["cell"]: r["valor"] for r in doc["data"].get("farm", [])}
    answers = doc["data"].setdefault("collection_answers", {})
    for q in updated.get("questions", []):
        origin = q.get("excel", {})
        value = farm.get(f"{origin.get('sheet')}!{origin.get('cell')}")
        if q["id"] not in answers and value not in (None, "None", ""):
            if q["type"] == "number":
                value = number(value, q["id"])
            elif q["type"] == "boolean":
                if str(value).casefold() not in {"sim", "não", "nao"}:
                    continue
                value = str(value).casefold() == "sim"
            answers[q["id"]] = value
    doc["reason"] = reason.strip()
    doc["changes"] = [
        {
            "field": "collection_definition",
            "before": definition_hash(previous["definition"]),
            "after": definition_hash(updated),
        }
    ]
    doc["draft"] = False
    try:
        validate_answers(updated, answers)
        validate_complete(doc)
    except (ValueError, TypeError):
        doc["draft"] = True
    return decode(encode(doc))


def update_participants(base, definition, reason):
    """Aplica somente a lista de participantes, associando respostas por ID estável."""
    from .definition import compile_definition, validate_answers

    if not reason.strip():
        raise ValueError("Informe o motivo da atualização dos participantes")
    compile_definition(definition)
    previous = configuration(base)
    old_ids = previous["participant_ids"]
    original_records = base["data"].get("judgment_records", [])
    recorded_ids = list(dict.fromkeys(r["participant"] for r in original_records))
    if "definition" not in base["data"] and len(recorded_ids) == len(old_ids):
        old_ids = recorded_ids
    old_index = {pid: i for i, pid in enumerate(old_ids)}
    updated_definition = copy.deepcopy(previous["definition"])
    people = copy.deepcopy(definition["participants"])
    for person in people:
        if "weight" not in person:
            person["weight"] = (
                base["weights"][old_index[person["id"]]] if person["id"] in old_index else 1.0
            )
    updated_definition["participants"] = people
    compiled = compile_definition(updated_definition)
    doc = copy.deepcopy(base)
    now = datetime.now(timezone.utc).isoformat()
    doc.update(id=str(uuid.uuid4()), parent_id=base["id"], created_utc=now, reason=reason.strip())
    doc["data"]["definition"] = updated_definition
    study = doc["data"]["study"]
    study["participants"] = compiled["participants"]
    study["participant_weights"] = compiled["participant_weights"]
    study["profile"] = "generic"  # O artigo original não é reescrito para uma nova composição.
    count = len(compiled["question_specs"])
    doc["data"]["judgments"] = [
        copy.deepcopy(base["data"]["judgments"][old_index[pid]])
        if pid in old_index
        else [None] * count
        for pid in compiled["participant_ids"]
    ]
    doc["weights"] = compiled["participant_weights"]
    doc["question_reasons"] = {
        str(i): copy.deepcopy(base.get("question_reasons", {}).get(str(old_index[pid]), {}))
        for i, pid in enumerate(compiled["participant_ids"])
        if pid in old_index
    }
    records = base["data"].get("judgment_records", [])
    source_ids = list(dict.fromkeys(r["participant"] for r in records))
    aliases = copy.deepcopy(base["data"].get("participant_record_ids", {}))
    for i, pid in enumerate(old_ids):
        if pid in source_ids:
            aliases[pid] = pid
        elif "definition" not in base["data"] and i < len(source_ids):
            aliases[pid] = source_ids[i]
    doc["data"]["participant_record_ids"] = aliases
    retired = copy.deepcopy(base.get("retired_participants", []))
    for pid, i in old_index.items():
        if pid not in compiled["participant_ids"]:
            retired.append(
                {
                    "id": pid,
                    "label": previous["participants"][i],
                    "judgments": copy.deepcopy(base["data"]["judgments"][i]),
                    "question_reasons": copy.deepcopy(
                        base.get("question_reasons", {}).get(str(i), {})
                    ),
                    "retired_utc": now,
                    "from_version": base["id"],
                }
            )
    doc["retired_participants"] = retired
    doc["changes"] = [
        {"field": "participants", "before": previous["definition"]["participants"], "after": people}
    ]
    doc["history"] = copy.deepcopy(base.get("history", [])) + [
        {
            key: copy.deepcopy(base[key])
            for key in ["id", "parent_id", "name", "created_utc", "reason", "changes"]
        }
    ]
    doc["data"]["warnings"] = list(
        dict.fromkeys(
            base["data"].get("warnings", [])
            + [
                "Composição dos participantes alterada por definição YAML; novas respostas precisam ser coletadas. A fonte original e versões anteriores foram preservadas."
            ]
        )
    )
    doc["draft"] = False
    try:
        validate_answers(updated_definition, doc["data"].get("collection_answers", {}))
        validate_complete(doc)
    except (ValueError, TypeError):
        doc["draft"] = True
    return decode(encode(doc))

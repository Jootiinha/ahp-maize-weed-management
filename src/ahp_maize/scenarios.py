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
from .analysis import evaluate
from .validation import validate_performance, number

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
    return json.loads(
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


def configuration(document):
    config = load_config()
    study = document["data"]["study"]
    config.update(study)
    return config


def calculate(document):
    config = configuration(document)
    return evaluate(document["data"], config, document["mode"], document["weights"])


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
        for field, count in [("participants", 3), ("alternatives", 4)]:
            labels = config[field]
            if (
                not isinstance(labels, list)
                or len(labels) != count
                or any(not isinstance(label, str) or not label.strip() for label in labels)
                or len(set(labels)) != count
            ):
                raise ValueError("Nomes ou dimensão do estudo incompatíveis")
        model = load_config()
        for spec, expected in zip(config["indicators"], model["indicators"], strict=True):
            for key in ["id", "unit", "parent", "ordinal"]:
                if spec[key] != expected[key]:
                    raise ValueError("Hierarquia/unidade incompatível com o método")
        limits = config["eligibility"]
        if not all(0 <= number(v) <= 100 for v in limits.values()):
            raise ValueError("Limites agronômicos devem estar entre 0 e 100")
        calculate(doc)
        return doc
    except (KeyError, TypeError, json.JSONDecodeError, AttributeError) as exc:
        raise ValueError("Arquivo de cenário incompleto ou inválido") from exc


def revise(base, performance, judgments, weights, limits, mode, name, reason):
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
    if mode == "recorded" and changes:
        raise ValueError(
            "Indicadores alterados requerem modo computed; recorded preserva julgamentos das alternativas"
        )
    if mode == "computed" and any(
        q[9:] != original[9:]
        for q, original in zip(judgments, base["data"]["judgments"], strict=True)
    ):
        raise ValueError(
            "No modo computed, Q10–Q51 são recalculadas; edite Q01–Q09 ou use recorded"
        )
    for field, old, new in [
        ("mode", base["mode"], mode),
        ("weights", base["weights"], weights),
        ("judgments", base["data"]["judgments"], judgments),
        ("eligibility", config["eligibility"], limits),
    ]:
        if old != new:
            changes.append({"field": field, "before": old, "after": new})
    doc["changes"] = changes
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
    calculate(doc)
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
        if path.read_text(encoding="utf-8") != content:
            raise ValueError(
                "Revisão já existe com conteúdo diferente; crie outra versão"
            ) from None
    return path


def read_saved(directory=ROOT / "data/scenarios"):
    return sorted(Path(directory).glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

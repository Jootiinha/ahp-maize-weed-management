"""Definição declarativa, validada e versionada do questionário e da hierarquia AHP."""

import copy
import hashlib
import json
import re
from itertools import combinations
from pathlib import Path
import yaml
from .validation import number


class DefinitionLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ValueError("As chaves do YAML devem ser texto")
            if key in result:
                raise ValueError(
                    f"Chave duplicada no YAML: {key} (linha {key_node.start_mark.line + 1})"
                )
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_definition(text):
    try:
        definition = yaml.load(text, Loader=DefinitionLoader)
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML inválido: {exc}") from exc
    compile_definition(definition)
    return definition


def load_definition(path):
    return parse_definition(Path(path).read_text(encoding="utf-8"))


def definition_hash(definition):
    return hashlib.sha256(
        json.dumps(definition, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def compile_definition(definition):
    if not isinstance(definition, dict) or definition.get("version") != 1:
        raise ValueError("Definição deve ter version: 1")
    for field in ["id", "title"]:
        if not isinstance(definition.get(field), str) or not definition[field].strip():
            raise ValueError(f"Definição sem {field}")
    seen = set()

    def entities(items, kind, minimum=1, maximum=None):
        if (
            not isinstance(items, list)
            or len(items) < minimum
            or (maximum and len(items) > maximum)
        ):
            raise ValueError(f"Quantidade inválida: {kind}")
        for item in items:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", item["id"])
            ):
                raise ValueError(f"ID inválido em {kind}")
            if item["id"] in seen:
                raise ValueError(f"ID duplicado: {item['id']}")
            seen.add(item["id"])
            if not isinstance(item.get("label"), str) or not item["label"].strip():
                raise ValueError(f"Rótulo ausente em {kind}")

    people = definition.get("participants")
    alts = definition.get("alternatives")
    criteria = definition.get("criteria")
    entities(people, "participantes")
    labels = [person["label"].strip() for person in people]
    if len(set(labels)) != len(labels):
        raise ValueError(
            "Rótulos dos participantes devem ser distintos; acrescente uma identificação para pessoas com o mesmo nome"
        )
    entities(alts, "alternativas", 2, 10)
    entities(criteria, "critérios", 1, 10)
    weights = [number(p.get("weight", 1)) for p in people]
    if any(w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError("Pesos dos participantes inválidos")
    indicators = []
    for i, c in enumerate(criteria):
        entities(c.get("indicators"), "subcritérios", 1, 10)
        for item in c["indicators"]:
            if item.get("preference") not in {"min", "max"} or item.get("conversion") not in {
                "ratio",
                "ordinal",
            }:
                raise ValueError(f"Preferência/conversão inválida: {item['id']}")
            if not isinstance(item.get("unit"), str) or not item["unit"].strip():
                raise ValueError("Unidade obrigatória no indicador")
            indicators.append(
                {
                    "id": item["id"],
                    "name": item["label"],
                    "unit": item["unit"],
                    "benefit": item["preference"] == "max",
                    "ordinal": item["conversion"] == "ordinal",
                    "parent": i,
                }
            )
    questions = definition.get("questions", [])
    if questions:
        entities(questions, "perguntas de coleta")
    for q in questions:
        if q.get("type") not in {"text", "number", "select", "boolean"}:
            raise ValueError(f"Tipo de pergunta inválido: {q['id']}")
        if q["type"] == "select":
            options = q.get("options")
            if (
                not isinstance(options, list)
                or not options
                or any(not isinstance(x, str) or not x.strip() for x in options)
                or len(set(options)) != len(options)
            ):
                raise ValueError(f"Opções inválidas: {q['id']}")
        if q.get("min") is not None:
            number(q["min"])
        if q.get("max") is not None:
            number(q["max"])
        if (
            q.get("min") is not None
            and q.get("max") is not None
            and number(q["min"]) > number(q["max"])
        ):
            raise ValueError("Limites da pergunta invertidos")
    limits = definition.get("eligibility", {})
    if not isinstance(limits, dict) or set(limits) - {"min_control", "max_damage"}:
        raise ValueError("Regras agronômicas desconhecidas")
    if limits:
        if set(limits) != {"min_control", "max_damage"}:
            raise ValueError("Defina controle mínimo e dano máximo juntos")
        indexed = {s["id"]: s for s in indicators}
        if any(k not in indexed or indexed[k]["unit"] != "%" for k in ["S31", "S32"]):
            raise ValueError("Elegibilidade exige S31 e S32 em porcentagem")
        if not indexed["S31"]["benefit"] or indexed["S32"]["benefit"]:
            raise ValueError("Elegibilidade exige maximizar controle e minimizar danos")
        limits = {k: number(v, k) for k, v in limits.items()}
        if any(not 0 <= v <= 100 for v in limits.values()):
            raise ValueError("Limites agronômicos devem estar entre 0 e 100")
    provenance = definition.get("provenance", {})
    if not isinstance(provenance, dict) or not isinstance(provenance.get("required", False), bool):
        raise ValueError("Configuração de fontes inválida")
    options = provenance.get("classifications", [])
    if (
        not isinstance(options, list)
        or any(not isinstance(v, str) or not v.strip() for v in options)
        or len(set(options)) != len(options)
    ):
        raise ValueError("Classificações de fonte inválidas")
    specs = []
    layout = []

    def add(mid, label, items, kind, **extra):
        start = len(specs)
        for left, right in combinations(items, 2):
            specs.append(
                {
                    "id": f"Q{len(specs) + 1:02d}",
                    "key": f"{mid}/{left['id']}/{right['id']}",
                    "matrix": mid,
                    "group": label,
                    "left_id": left["id"],
                    "right_id": right["id"],
                    "left": left["label"],
                    "right": right["label"],
                    "kind": kind,
                }
            )
        layout.append(
            {
                "id": mid,
                "size": len(items),
                "start": start,
                "stop": len(specs),
                "kind": kind,
                **extra,
            }
        )

    add("criteria", "Critérios principais", criteria, "criteria")
    for i, c in enumerate(criteria):
        if len(c["indicators"]) > 1:
            add(
                c["id"], f"Subcritérios · {c['label']}", c["indicators"], "subcriteria", criterion=i
            )
    preferences = len(specs)
    for i, spec in enumerate(indicators):
        add(spec["id"], spec["name"], alts, "alternatives", indicator=i)
    return {
        "definition": copy.deepcopy(definition),
        "definition_hash": definition_hash(definition),
        "profile": definition.get("profile", "generic"),
        "eligibility": limits,
        "provenance": copy.deepcopy(provenance),
        "participants": [p["label"] for p in people],
        "participant_ids": [p["id"] for p in people],
        "participant_weights": weights,
        "criteria": [c["label"] for c in criteria],
        "criteria_en": [c.get("label_en", c["label"]) for c in criteria],
        "alternatives": [a["label"] for a in alts],
        "alternatives_en": [a.get("label_en", a["label"]) for a in alts],
        "indicators": indicators,
        "matrix_layout": layout,
        "question_specs": specs,
        "preference_count": preferences,
    }


def validate_answers(definition, answers, complete=True):
    for q in definition.get("questions", []):
        value = answers.get(q["id"])
        if value is None or value == "":
            if complete and q.get("required", False):
                raise ValueError(f"Resposta obrigatória: {q['label']}")
            continue
        kind = q["type"]
        if kind == "number":
            value = number(value, q["label"])
            if q.get("min") is not None and value < number(q["min"]):
                raise ValueError(f"Abaixo do mínimo: {q['label']}")
            if q.get("max") is not None and value > number(q["max"]):
                raise ValueError(f"Acima do máximo: {q['label']}")
        elif kind == "select" and value not in q["options"]:
            raise ValueError(f"Opção inválida: {q['label']}")
        elif kind == "boolean" and not isinstance(value, bool):
            raise ValueError(f"Resposta deve ser sim/não: {q['label']}")
        elif kind == "text" and not isinstance(value, str):
            raise ValueError(f"Resposta deve ser texto: {q['label']}")


def matrix_plan(config):
    """Plano derivado das dimensões reais, inclusive para snapshots legados."""
    layout = []
    start = 0

    def add(kind, size, **extra):
        nonlocal start
        stop = start + size * (size - 1) // 2
        layout.append(dict(kind=kind, size=size, start=start, stop=stop, **extra))
        start = stop

    add("criteria", len(config["criteria"]))
    for i in range(len(config["criteria"])):
        count = sum(s["parent"] == i for s in config["indicators"])
        if count > 1:
            add("subcriteria", count, criterion=i)
    for i in range(len(config["indicators"])):
        add("alternatives", len(config["alternatives"]), indicator=i)
    return layout


def legacy_definition(study):
    """Captura a estrutura de um cenário antigo; nunca aplica outro YAML sobre suas respostas."""
    return {
        "version": 1,
        "id": "milho-lorena",
        "profile": "maize",
        "title": "Estudo importado",
        "participants": [
            {"id": f"P{i + 1}", "label": label, "weight": study["participant_weights"][i]}
            for i, label in enumerate(study["participants"])
        ],
        "alternatives": [
            {"id": f"A{i + 1}", "label": label} for i, label in enumerate(study["alternatives"])
        ],
        "criteria": [
            {
                "id": f"C{i + 1}",
                "label": label,
                "indicators": [
                    {
                        "id": s["id"],
                        "label": s["name"],
                        "unit": s["unit"],
                        "preference": "max" if s["benefit"] else "min",
                        "conversion": "ordinal" if s["ordinal"] else "ratio",
                    }
                    for s in study["indicators"]
                    if s["parent"] == i
                ],
            }
            for i, label in enumerate(study["criteria"])
        ],
        "questions": [],
    }


def starter_definition():
    """Estrutura inicial editável; nenhuma resposta ou medição é pré-preenchida."""
    return {
        "version": 1,
        "id": "novo-estudo",
        "profile": "generic",
        "title": "Novo estudo",
        "participants": [{"id": "P1", "label": "Participante 1", "weight": 1}],
        "alternatives": [
            {"id": "A1", "label": "Alternativa 1"},
            {"id": "A2", "label": "Alternativa 2"},
        ],
        "criteria": [
            {
                "id": "C1",
                "label": "Critério 1",
                "indicators": [
                    {
                        "id": "S1",
                        "label": "Indicador 1",
                        "unit": "unidade",
                        "preference": "min",
                        "conversion": "ratio",
                    },
                ],
            }
        ],
        "questions": [],
        "provenance": {"required": False},
    }

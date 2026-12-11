"""Mapeamento confirmado de Coleta AHP.xlsm, formulário 1.1."""

import re
from itertools import combinations
import numpy as np
from .validation import number, saaty, validate_performance


def read_native(book, config, mode):
    if (
        len(config["alternatives"]) != 4
        or len(config["indicators"]) != 7
        or len(config["question_specs"]) != 51
    ):
        raise ValueError(
            "A estrutura YAML é diferente do formulário Excel legado; crie um novo estudo pelo YAML"
        )
    ws = book["Dados"]
    data = np.full((7, 4), np.nan)
    sources = []
    alternative_names = {}
    indicator_names = {}
    seen = set()
    for row in ws:
        a, indicator, value, kind, source, note = [c.value for c in row[:6]]
        if not re.match(r"^A[1-4] ", str(a)) or not re.match(r"^S\d\d ", str(indicator)):
            continue
        aid = int(a[1]) - 1
        sid = str(indicator).split()[0]
        ids = [s["id"] for s in config["indicators"]]
        if sid not in ids:
            raise ValueError(f"Indicador desconhecido {sid}")
        k = ids.index(sid)
        if (k, aid) in seen:
            raise ValueError("Indicador duplicado")
        seen.add((k, aid))
        expected = config["schema"]["native_indicator_labels"][k]
        if indicator != expected or not source or not kind:
            raise ValueError(f"Nomenclatura, unidade ou fonte incompatível: Dados!B{row[0].row}")
        alternative_names.setdefault(aid, str(a).split(" ", 1)[1])
        if alternative_names[aid] != str(a).split(" ", 1)[1]:
            raise ValueError("Nomenclatura divergente da alternativa")
        indicator_names[sid] = str(indicator).split(" ", 1)[1].split(" (")[0]
        data[k, aid] = number(value, f"Dados!C{row[0].row}")
        sources.append(
            {
                "alternative": aid,
                "indicator": sid,
                "value": data[k, aid],
                "classification": kind,
                "classification_cell": f"Dados!D{row[0].row}",
                "source": source,
                "notes": note,
                "cell": f"Dados!C{row[0].row}",
            }
        )
    data = validate_performance(data, config)
    judgments = []
    records = []
    warnings = []
    expected_pairs = (
        list(combinations(["C1", "C2", "C3", "C4"], 2))
        + [("Capacidade", "Trabalho"), ("Controle", "Milho"), ("Energia", "Herbicidas")]
        + list(combinations(["A1", "A2", "A3", "A4"], 2)) * 7
    )
    for name in config["schema"]["sheets"]["participants"]:
        qs = {}
        for row in book[name]:
            q, a, b, choice, intensity, reason = [c.value for c in row[:6]]
            if not re.fullmatch(r"Q\d{2}", str(q)):
                continue
            index = int(q[1:]) - 1
            if index not in range(51) or q in qs:
                raise ValueError(f"Questão inesperada/duplicada {name}/{q}")
            left, right = expected_pairs[index]
            if not str(a).startswith(left) or not str(b).startswith(right):
                raise ValueError(f"Ordem incompatível: {name}/{q}")
            force = number(intensity, f"{name}!E{row[0].row}")
            if force not in range(1, 10):
                raise ValueError(f"Força fora de 1–9: {name}/{q}")
            if choice == "Igual":
                if force != 1:
                    raise ValueError("Igual requer força 1")
                ratio = 1.0
            elif choice == a or choice == b:
                if force == 1:
                    raise ValueError("Força 1 requer Igual")
                ratio = force if choice == a else 1 / force
            else:
                raise ValueError(f"Escolha incompatível: {name}/{q}")
            if not reason:
                warnings.append(f"Justificativa ausente: {name}/{q}")
            qs[q] = saaty(ratio)
            records.append(
                {
                    "participant": name,
                    "question": q,
                    "left": a,
                    "right": b,
                    "choice": choice,
                    "intensity": force,
                    "ratio": ratio,
                    "reason": reason,
                    "cell": f"{name}!D{row[0].row}:F{row[0].row}",
                }
            )
        count = 51 if mode == "recorded" else 9
        if any(f"Q{i:02d}" not in qs for i in range(1, count + 1)):
            raise ValueError(f"Comparação ausente: {name}")
        judgments.append([qs[f"Q{i:02d}"] for i in range(1, count + 1)])
        if "não são respostas individuais" in str(book[name]["B3"].value):
            warnings.append(
                f"{name}!B3 classifica Q10–Q51 como simulação; pesquisador relata validação posterior. Confirmar atualização documental, sem sobrescrever julgamentos."
            )
    farm = book["Fazenda"]
    limits = {"min_control": number(farm["B34"].value), "max_damage": number(farm["B35"].value)}
    metadata = [
        {
            "campo": str(farm[f"A{i}"].value),
            "valor": str(farm[f"B{i}"].value),
            "cell": f"Fazenda!B{i}",
        }
        for i in [
            7,
            8,
            9,
            10,
            11,
            12,
            13,
            14,
            18,
            19,
            20,
            21,
            31,
            32,
            33,
            34,
            35,
            36,
            37,
            38,
            39,
            41,
            42,
            44,
        ]
    ]
    # Não exportar B6 (identificação fiscal) nem a ficha completa de participantes.
    if any(
        s["alternative"] == 3
        and s["indicator"] in {"S31", "S32"}
        and "hipótese" in str(s["classification"]).casefold()
        for s in sources
    ):
        warnings.append(
            "Dados!D32:D33 classificam controle/danos do robô como hipóteses; pesquisador informa observações de campo. Preservadas ambas as proveniências; requer reconciliação editorial."
        )
    from .config import ROOT, read_yaml

    prototype = read_yaml(ROOT / "data/supplementary/prototype.yaml")
    participants = [
        str(book[name]["B2"].value).split(".")[0].strip()
        for name in config["schema"]["sheets"]["participants"]
    ]
    if any(not name or name == "None" for name in participants):
        raise ValueError("Identificação do participante ausente")
    if str(farm["B38"].value).strip().casefold() != "sim":
        raise ValueError("Pesos iguais não confirmados em Fazenda!B38; definir regra de ponderação")
    # Os rótulos C1–C4 são registrados em Q01–Q06, sem alterar a ordem do método.
    criteria = {}
    for record in records[:6]:
        for label in [record["left"], record["right"]]:
            code, title = label.split(" ", 1)
            if code in criteria and criteria[code] != title:
                raise ValueError("Nomenclatura divergente de critério")
            criteria[code] = title
    indicators = [dict(spec, name=indicator_names[spec["id"]]) for spec in config["indicators"]]
    for i, spec in enumerate(indicators):
        preference = str(ws[f"B{39 + i}"].value)
        if not preference.startswith(("Maior", "Menor")):
            raise ValueError(f"Sentido de preferência ausente: Dados!B{39 + i}")
        spec["benefit"] = preference.startswith("Maior")
    # Composição monetária explicitamente descrita em F29; não inferir potência ou consumo medido.
    note = str(ws["F29"].value)
    components = {}
    for key, label in {
        "electricity": "Energia",
        "labor": "trabalho",
        "depreciation": "depreciação",
        "maintenance": "manutenção",
    }.items():
        match = re.search(label + r"\s+R\$\s*([0-9]+(?:[.,][0-9]+)?)(?![0-9.,])", note, re.I)
        if not match:
            raise ValueError(f"Componente de custo {label} ausente/incompatível em Dados!F29")
        components[key] = number(match.group(1), "Dados!F29")
    study = {
        "participants": participants,
        "participant_weights": [1.0] * len(participants),
        "criteria": [criteria[f"C{i}"] for i in range(1, 5)],
        "alternatives": [alternative_names[i] for i in range(4)],
        "indicators": indicators,
        "eligibility": limits,
        "robot": prototype,
        "robot_cost_components": components,
    }
    from .excel_reader import read_collection_answers

    return {
        "performance": data,
        "study": study,
        "judgments": judgments,
        "farm": metadata,
        "sources": sources,
        "reconstructed": False,
        "warnings": warnings,
        "judgment_records": records,
        "eligibility_limits": limits,
        "collection_answers": read_collection_answers(book, config["definition"]),
    }

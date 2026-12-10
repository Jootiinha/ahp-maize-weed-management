import copy
import pytest
import numpy as np
from ahp_maize.definition import compile_definition, load_definition, validate_answers
from ahp_maize.scenarios import new_study, calculate, save, decode, encode, configuration
from ahp_maize.questionnaire import question_rows, parse_questions
from ahp_maize.config import ROOT


@pytest.fixture
def custom():
    return {
        "version": 1,
        "id": "equipamentos",
        "title": "Escolha de equipamentos",
        "participants": [{"id": "P1", "label": "Pessoa 1"}, {"id": "P2", "label": "Pessoa 2"}],
        "alternatives": [{"id": f"A{i}", "label": f"Equipamento {i}"} for i in range(1, 4)],
        "criteria": [
            {
                "id": "C1",
                "label": "Investimento",
                "indicators": [
                    {
                        "id": "S1",
                        "label": "Preço",
                        "unit": "BRL",
                        "preference": "min",
                        "conversion": "ratio",
                    }
                ],
            },
            {
                "id": "C2",
                "label": "Operação",
                "indicators": [
                    {
                        "id": f"S{i}",
                        "label": f"Indicador {i}",
                        "unit": "h",
                        "preference": "min",
                        "conversion": "ratio",
                    }
                    for i in range(2, 5)
                ],
            },
        ],
        "questions": [
            {"id": "cidade", "label": "Cidade", "type": "text", "required": True},
            {
                "id": "sistema",
                "label": "Sistema",
                "type": "select",
                "options": ["Novo", "Existente"],
            },
            {"id": "area", "label": "Área", "type": "number", "min": 0},
            {"id": "aceite", "label": "Estrutura aceita?", "type": "boolean"},
        ],
    }


def test_original_definition_generates_exact_structure():
    compiled = compile_definition(load_definition(ROOT / "questionario.yaml"))
    assert len(compiled["question_specs"]) == 51
    assert compiled["preference_count"] == 9
    assert len(compiled["matrix_layout"]) == 11
    assert len({s["key"] for s in compiled["question_specs"]}) == 51


def test_different_dimensions_and_math(custom):
    compiled = compile_definition(custom)
    assert len(compiled["question_specs"]) == 16
    assert compiled["preference_count"] == 4
    assert len(compiled["matrix_layout"]) == 6
    doc = new_study(custom)
    assert all(v is None for row in doc["data"]["judgments"] for v in row)
    doc["data"]["performance"] = [[10, 20, 30]] * 4
    doc["data"]["judgments"] = [[1.0] * 16 for _ in range(2)]
    doc["data"]["collection_answers"] = {"cidade": "Lorena"}
    doc["draft"] = False
    r = calculate(doc)
    assert len(r["matrices"]) == 3
    assert r["results"][-1]["priorities"] == pytest.approx([1 / 3] * 3)
    assert r["results"][-1]["global"] == pytest.approx([0.5, 1 / 6, 1 / 6, 1 / 6])
    doc["mode"] = "computed"
    p = calculate(doc)["results"][-1]["priorities"]
    assert p[0] > p[1] > p[2]
    assert np.isclose(sum(p), 1)


def test_snapshot_keeps_its_structure(custom, monkeypatch):
    import ahp_maize.definition as definitions

    doc = new_study(custom)
    original = encode(doc)

    def root_must_not_be_read(*args):
        pytest.fail("O cenário deve usar sua definição congelada")

    monkeypatch.setattr(definitions, "load_definition", root_must_not_be_read)
    restored = decode(original)
    assert len(configuration(restored)["question_specs"]) == 16
    assert question_rows(restored, 0)[-1]["Questão"] == "Q16"


def test_draft_collection_roundtrip(custom, tmp_path):
    from ahp_maize.scenarios import draft_revision

    doc = new_study(custom)
    rows = question_rows(doc, 0)
    rows[0].update(Escolha="A", Intensidade=3)
    values, reasons = parse_questions(
        rows, configuration(doc)["question_specs"], allow_incomplete=True
    )
    q = copy.deepcopy(doc["data"]["judgments"])
    q[0] = values
    partial = draft_revision(doc, q, {"cidade": "Lorena"}, {"0": reasons})
    file = save(partial, tmp_path)
    restored = decode(file.read_text())
    assert restored["draft"]
    assert restored["data"]["judgments"][0][0] == 3
    assert restored["data"]["judgments"][0][1] is None
    assert restored["data"]["collection_answers"]["cidade"] == "Lorena"


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d["alternatives"].append(d["alternatives"][0]),
        lambda d: d["questions"][1].update(options=["A", "A"]),
        lambda d: d["criteria"][0]["indicators"][0].update(preference="whatever"),
    ],
)
def test_invalid_definitions(custom, change):
    change(custom)
    with pytest.raises(ValueError):
        compile_definition(custom)


def test_collection_validation(custom):
    with pytest.raises(ValueError, match="obrigatória"):
        validate_answers(custom, {})
    with pytest.raises(ValueError, match="Opção"):
        validate_answers(custom, {"cidade": "Lorena", "sistema": "Inválido"})
    with pytest.raises(ValueError, match="mínimo"):
        validate_answers(custom, {"cidade": "Lorena", "area": -1})
    validate_answers(custom, {"cidade": "Lorena", "area": 0, "aceite": False})


def test_generic_json_pipeline(custom, tmp_path):
    from ahp_maize.pipeline import run

    doc = new_study(custom)
    doc["data"]["performance"] = [[10, 20, 30]] * 4
    doc["data"]["judgments"] = [[1.0] * 16] * 2
    doc["data"]["collection_answers"] = {"cidade": "Lorena"}
    doc["draft"] = False
    path = save(doc, tmp_path / "inputs")
    result = run(path, tmp_path / "outputs", ROOT / "config/study.yaml")
    assert result["results"][-1]["priorities"] == pytest.approx([1 / 3] * 3)
    assert (tmp_path / "outputs/tables/results.xlsx").exists()


def test_single_criterion_and_participant(custom):
    custom["criteria"] = custom["criteria"][:1]
    custom["participants"] = custom["participants"][:1]
    custom["alternatives"] = custom["alternatives"][:2]
    doc = new_study(custom)
    doc["data"]["collection_answers"] = {"cidade": "Local sintético"}
    doc["draft"] = False
    doc["data"]["performance"] = [[10, 20]]
    doc["data"]["judgments"] = [[3.0]]
    result = calculate(doc)
    assert result["results"][-1]["priorities"] == pytest.approx([0.75, 0.25])
    assert result["sensitivity"]["criteria"] == []


def test_duplicate_yaml_keys_and_invalid_syntax():
    from ahp_maize.definition import parse_definition

    with pytest.raises(ValueError, match="duplicada"):
        parse_definition("version: 1\nversion: 1")
    with pytest.raises(ValueError, match="YAML inválido"):
        parse_definition("version: [")

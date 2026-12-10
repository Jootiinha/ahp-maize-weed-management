import copy
from pathlib import Path
import pytest
from ahp_maize.scenarios import (
    import_workbook,
    configuration,
    update_participants,
    encode,
    decode,
    calculate,
    revise,
)
from ahp_maize.questionnaire import question_rows

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def source():
    if not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte não distribuída")
    return import_workbook(ROOT / "Coleta AHP.xlsm")


def test_add_remove_reorder_by_id_and_preserve_source(source):
    original = encode(source)
    d = copy.deepcopy(source["data"]["definition"])
    old = source["data"]["judgments"]
    d["participants"] = [
        {"id": "Ana", "label": "Ana", "weight": 2},
        d["participants"][2],
        d["participants"][0],
    ]
    updated = update_participants(source, d, "Mudança da equipe")
    assert source == decode(original)
    assert configuration(updated)["participant_ids"] == ["Ana", "Luiz", "Joao"]
    assert updated["data"]["judgments"][0] == [None] * 51
    assert updated["data"]["judgments"][1] == old[2]
    assert updated["data"]["judgments"][2] == old[0]
    assert updated["retired_participants"][-1]["id"] == "Henrique"
    assert updated["retired_participants"][-1]["judgments"] == old[1]
    assert updated["draft"]
    rows = question_rows(updated, 0)
    assert rows[0]["Escolha"] is None and rows[0]["Justificativa"] == ""
    assert (
        question_rows(updated, 1)[0]["Justificativa"]
        == question_rows(source, 2)[0]["Justificativa"]
    )
    assert decode(encode(updated))["data"]["judgments"] == updated["data"]["judgments"]


@pytest.mark.parametrize("count", [1, 4, 7])
def test_variable_participant_count(source, count):
    d = copy.deepcopy(source["data"]["definition"])
    if count < 3:
        d["participants"] = d["participants"][:count]
    else:
        d["participants"] += [
            {"id": f"Extra{i}", "label": f"Pessoa extra {i}", "weight": 1} for i in range(count - 3)
        ]
    updated = update_participants(source, d, "Dimensionamento da equipe")
    assert len(updated["data"]["judgments"]) == count
    if count > 3:
        assert updated["draft"]
        assert all(x is None for row in updated["data"]["judgments"][3:] for x in row)
    else:
        assert not updated["draft"]
        assert len(calculate(updated)["results"]) == count + 1


def test_existing_names_and_weights_can_change_without_reassigning_answers(source):
    source["weights"] = [2, 3, 4]
    d = copy.deepcopy(source["data"]["definition"])
    for p in d["participants"]:
        p.pop("weight")
    d["participants"][0]["label"] = "João · proprietário"
    updated = update_participants(source, d, "Atualizar identificação")
    assert updated["weights"] == [2, 3, 4]
    assert configuration(updated)["participants"][0] == "João · proprietário"
    assert updated["data"]["judgments"] == source["data"]["judgments"]


def test_computed_mode_requires_only_preferences_of_new_participant(source):
    d = copy.deepcopy(source["data"]["definition"])
    d["participants"].append({"id": "Ana", "label": "Ana", "weight": 1})
    updated = update_participants(source, d, "Incluir Ana")
    q = copy.deepcopy(updated["data"]["judgments"])
    q[-1][:9] = [1.0] * 9
    completed = revise(
        updated,
        updated["data"]["performance"],
        q,
        updated["weights"],
        updated["data"]["study"]["eligibility"],
        "computed",
        "Equipe ampliada",
        "Simulação por indicadores",
    )
    assert not completed["draft"]
    assert completed["data"]["judgments"][-1][9:] == [None] * 42
    assert len(calculate(completed)["results"]) == 5
    assert decode(encode(completed))["weights"] == [1.0, 1.0, 1.0, 1.0]


def test_legacy_snapshot_uses_original_sheet_ids(source):
    d = copy.deepcopy(source["data"]["definition"])
    source["data"].pop("definition")
    d["participants"] = list(reversed(d["participants"]))
    updated = update_participants(source, d, "Atualizar cenário anterior")
    assert updated["data"]["judgments"][0] == source["data"]["judgments"][2]


def test_import_excel_applies_yaml_roster(source, monkeypatch):
    import ahp_maize.definition as definitions

    requested = copy.deepcopy(source["data"]["definition"])
    requested["participants"].append({"id": "Ana", "label": "Ana", "weight": 1})
    monkeypatch.setattr(definitions, "load_definition", lambda *args: copy.deepcopy(requested))
    imported = import_workbook(ROOT / "Coleta AHP.xlsm")
    assert len(imported["data"]["judgments"]) == 4
    assert imported["data"]["judgments"][:3] == source["data"]["judgments"]
    assert imported["data"]["judgments"][3] == [None] * 51
    assert imported["draft"]


@pytest.mark.parametrize("invalid_id", [None, True, 123])
def test_participant_ids_must_be_explicit_text(source, invalid_id):
    from ahp_maize.definition import compile_definition

    definition = copy.deepcopy(source["data"]["definition"])
    definition["participants"].append({"id": invalid_id, "label": "Pessoa nova"})
    with pytest.raises(ValueError, match="ID inválido"):
        compile_definition(definition)

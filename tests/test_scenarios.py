import copy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import pytest
from ahp_maize.config import ROOT
from ahp_maize.scenarios import import_workbook, revise, encode, decode, calculate, save


@pytest.fixture
def doc():
    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Planilha não distribuída")
    return import_workbook(path)


def test_json_reopens_without_excel(doc):
    restored = decode(encode(doc))
    result = calculate(restored)
    assert result["results"][-1]["priorities"] == pytest.approx(
        [0.1813411433, 0.156086013, 0.336681516, 0.325891328], abs=1e-8
    )
    assert len(result["matrices"]) == 4


def edited(doc, **overrides):
    data = doc["data"]
    args = dict(
        performance=copy.deepcopy(data["performance"]),
        judgments=copy.deepcopy(data["judgments"]),
        weights=doc["weights"],
        limits=data["study"]["eligibility"],
        mode="computed",
        name="Teste",
        reason="Hipótese operacional",
    )
    args.update(overrides)
    return revise(doc, **args)


def test_robot_capacity_changes_ranking_without_mutation(doc):
    original = encode(doc)
    performance = copy.deepcopy(doc["data"]["performance"])
    performance[1][3] = 0.3333
    child = edited(doc, performance=performance)
    p = calculate(child)["results"][-1]["priorities"]
    assert p[3] > p[2]
    assert encode(doc) == original
    assert child["parent_id"] == doc["id"]
    assert child["history"][0]["id"] == doc["id"]
    assert any(c["field"] == "S21/Robô" for c in child["changes"])
    assert child["data"]["sources"] == doc["data"]["sources"]


def test_recorded_rejects_indicator_changes(doc):
    performance = copy.deepcopy(doc["data"]["performance"])
    performance[0][3] = 200
    with pytest.raises(ValueError, match="computed"):
        edited(doc, performance=performance, mode="recorded")


def test_invalid_scenario(doc):
    with pytest.raises(ValueError, match="motivo"):
        edited(doc, reason="")
    with pytest.raises(ValueError):
        edited(doc, weights=[0, 0, 0])
    with pytest.raises(ValueError):
        edited(doc, limits={"min_control": 101, "max_damage": 10})
    invalid = copy.deepcopy(doc)
    del invalid["source"]
    with pytest.raises(ValueError, match="incompleto"):
        decode(encode(invalid))
    invalid = copy.deepcopy(doc)
    invalid["data"]["judgments"][0][0] = 1.5
    with pytest.raises(ValueError, match="Saaty"):
        decode(encode(invalid))
    invalid = copy.deepcopy(doc)
    invalid["data"]["study"]["indicators"][0]["parent"] = 3
    with pytest.raises(ValueError, match="Hierarquia"):
        decode(encode(invalid))


def test_save_is_append_only_and_roundtrip(doc, tmp_path):
    file = save(doc, tmp_path)
    assert file == save(doc, tmp_path)
    updated = edited(doc)
    save(updated, tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 2
    assert json.loads(file.read_text()) == doc
    forged = copy.deepcopy(doc)
    forged["name"] = "Sobrescrever"
    with pytest.raises(ValueError, match="conteúdo diferente"):
        save(forged, tmp_path)


def test_consistency_and_eligibility_remain_visible(doc):
    performance = copy.deepcopy(doc["data"]["performance"])
    performance[3][3] = 70
    child = edited(doc, performance=performance)
    result = calculate(child)
    assert not result["eligible"][3]
    assert np.isclose(sum(result["results"][-1]["priorities"]), 1)
    assert any("inelegível" in text for text in result["warnings"])


def test_json_runs_scientific_pipeline_without_excel(doc, tmp_path, monkeypatch):
    import ahp_maize.pipeline as pipeline

    monkeypatch.setattr(
        pipeline, "read_excel", lambda *args: pytest.fail("Excel não deve ser consultado")
    )
    child = edited(doc)
    path = save(child, tmp_path / "scenarios")
    output = tmp_path / "analysis"
    result = pipeline.run(path, output, ROOT / "config/study.yaml")
    manifest = json.loads((output / "metadata/manifest.json").read_text())
    assert manifest["mode"] == "computed"
    assert manifest["scenario"]["id"] == child["id"]
    assert result["results"][-1]["priorities"] == pytest.approx(
        calculate(child)["results"][-1]["priorities"]
    )

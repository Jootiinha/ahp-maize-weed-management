"""Contratos HTTP da interface, com armazenamento isolado e o motor AHP real."""

import copy
import io
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from ahp_maize.web import create_app
from ahp_maize.scenarios import decode, calculate

ROOT = Path(__file__).resolve().parents[1]
HEADERS = {"X-AHP-Client": "web"}


@pytest.fixture
def client(tmp_path):
    app = create_app(data_directory=tmp_path / "versions")
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def imported(client):
    if not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte não distribuída")
    response = client.post("/api/import", json={"project": True}, headers=HEADERS)
    assert response.status_code == 200, response.json
    return response.json


def body(snapshot):
    doc = snapshot["document"]
    return json.loads(
        json.dumps(
            {
                "document": doc,
                "questions": snapshot["questions"],
                "performance": doc["data"]["performance"],
                "weights": doc["weights"],
                "limits": snapshot["config"]["eligibility"],
                "mode": doc["mode"],
                "name": "Cenário HTTP",
                "reason": "Validação da interface web",
                "answers": doc["data"].get("collection_answers", {}),
            }
        )
    )


def test_static_application_and_local_api_boundary(client):
    page = client.get("/")
    assert page.status_code == 200
    assert 'lang="pt-BR"' in page.text
    for path in ["app.js", "styles.css"]:
        assert client.get("/assets/" + path).status_code == 200
    assert client.post("/api/new", json={}).status_code == 403
    assert (
        client.post(
            "/api/new", json={}, headers={**HEADERS, "Origin": "https://other.example"}
        ).status_code
        == 403
    )
    assert client.get("/api/scenarios/invalid").status_code == 404
    assert "no-store" in client.get("/api/bootstrap").headers["Cache-Control"]


def test_import_preserves_regression_and_all_questions(imported):
    np.testing.assert_allclose(
        imported["result"]["results"][-1]["priorities"],
        [0.1813411433, 0.1560860130, 0.3366815160, 0.3258913278],
        atol=1e-9,
    )
    assert len(imported["questions"]) == 3
    for rows in imported["questions"]:
        assert [r["Questão"] for r in rows] == [f"Q{i:02d}" for i in range(1, 52)]
        assert all(r["Escolha"] in {"A", "B", "Igual"} for r in rows)
        assert all(r["Justificativa"] for r in rows)


def test_simulate_save_reopen_and_append_only(client, imported):
    request = body(imported)
    request["mode"] = "computed"
    request["weights"] = [1, 2, 1]
    response = client.post("/api/calculate", json=request, headers=HEADERS)
    assert response.status_code == 200, response.json
    calculated = response.json
    doc = calculated["document"]
    assert doc["parent_id"] == imported["document"]["id"]
    assert doc["weights"] == [1, 2, 1]
    assert all(len(q) == 51 for q in calculated["questions"])
    assert client.post("/api/save", json={"document": doc}, headers=HEADERS).status_code == 200
    # A repeated save is idempotent; changing the same ID cannot overwrite history.
    assert client.post("/api/save", json={"document": doc}, headers=HEADERS).status_code == 200
    changed = copy.deepcopy(doc)
    changed["name"] = "Overwrite attempt"
    assert client.post("/api/save", json={"document": changed}, headers=HEADERS).status_code == 400
    reopened = client.get(f"/api/scenarios/{doc['id']}").json
    assert reopened["document"] == doc
    assert len(client.get("/api/bootstrap").json["saved"]) == 1
    np.testing.assert_allclose(
        calculate(decode(json.dumps(doc)))["results"][-1]["priorities"],
        reopened["result"]["results"][-1]["priorities"],
    )


def test_last_question_and_justification_round_trip(client, imported):
    request = body(imported)
    request["questions"][2][-1].update(Escolha="A", Intensidade=7, Justificativa="Q51 revisada")
    response = client.post("/api/calculate", json=request, headers=HEADERS)
    assert response.status_code == 200, response.json
    doc = response.json["document"]
    assert doc["data"]["judgments"][2][-1] == 7
    assert response.json["questions"][2][-1]["Justificativa"] == "Q51 revisada"
    assert imported["document"]["data"]["judgments"][2][-1] != 7


@pytest.mark.parametrize(
    "invalid",
    ["performance", "missing_question", "scale", "weights", "empty_weights", "limits", "mode"],
)
def test_invalid_scenarios_fail_explicitly(client, imported, invalid):
    request = body(imported)
    if invalid == "performance":
        request["performance"][0][0] *= 2  # recorded forbids this change
    elif invalid == "missing_question":
        request["questions"][0].pop()
    elif invalid == "scale":
        request["questions"][0][0]["Intensidade"] = 10
    elif invalid == "weights":
        request["weights"] = [-1, 1, 1]
    elif invalid == "empty_weights":
        request["weights"] = []
    elif invalid == "limits":
        request["limits"] = {"unknown": 20}
    else:
        request["mode"] = "unknown"
    response = client.post("/api/calculate", json=request, headers=HEADERS)
    assert response.status_code == 400
    assert response.json["error"]
    assert client.get("/api/bootstrap").json["saved"] == []


def test_generic_yaml_draft_and_complete_without_excel(tmp_path):
    app = create_app(
        tmp_path / "saved",
        ROOT / "tests/fixtures/equipment_study.yaml",
        tmp_path / "no-source.xlsx",
    )
    client = app.test_client()
    assert not client.get("/api/bootstrap").json["workbook_available"]
    snapshot = client.post("/api/new", json={}, headers=HEADERS).json
    assert snapshot["result"] is None
    assert len(snapshot["questions"]) == 2
    assert len(snapshot["questions"][0]) == 16
    request = body(snapshot)
    request["answers"] = {"local": "Lorena", "finalidade": "Substituição", "treinamento": False}
    request["performance"] = [[10.0, 20.0, 30.0]] * 4
    request["weights"] = [2, 1]
    request["mode"] = "computed"
    draft = client.post("/api/draft", json=request, headers=HEADERS)
    assert draft.status_code == 200, draft.json
    assert draft.json["result"] is None
    assert draft.json["document"]["weights"] == [2, 1]
    assert draft.json["document"]["mode"] == "computed"
    request = body(draft.json)
    request["mode"] = "recorded"
    for rows in request["questions"]:
        for row in rows:
            row.update(Escolha="Igual", Intensidade=1)
    completed = client.post("/api/calculate", json=request, headers=HEADERS)
    assert completed.status_code == 200, completed.json
    assert not completed.json["document"]["draft"]
    assert len(completed.json["result"]["results"][-1]["priorities"]) == 3


def test_participants_apply_yaml_and_keep_pending_answers(tmp_path, imported):
    definition = copy.deepcopy(imported["document"]["data"]["definition"])
    definition["participants"].insert(0, {"id": "Ana", "label": "Ana", "weight": 1})
    path = tmp_path / "questionario.yaml"
    path.write_text(yaml.safe_dump(definition, allow_unicode=True))
    client = create_app(tmp_path / "saved", path).test_client()
    request = body(imported)
    request["questions"][1][0].update(Escolha="A", Intensidade=5, Justificativa="Coleta pendente")
    request.update(dirty=True, roster_reason="Incluir Ana")
    response = client.post("/api/participants", json=request, headers=HEADERS)
    assert response.status_code == 200, response.json
    snapshot = response.json
    assert snapshot["config"]["participants"] == ["Ana", "João", "Henrique", "Luiz"]
    assert snapshot["document"]["draft"]
    assert snapshot["questions"][0][0]["Justificativa"] == ""
    assert snapshot["questions"][0][0]["Escolha"] is None
    assert snapshot["questions"][2][0]["Justificativa"] == "Coleta pendente"
    assert snapshot["document"]["data"]["judgments"][2][0] == 5
    assert len(client.get("/api/bootstrap").json["saved"]) == 2


@pytest.mark.parametrize("suffix", ["yaml", "json", "xlsm"])
def test_upload_supported_formats(client, imported, suffix):
    content = {
        "yaml": (ROOT / "tests/fixtures/equipment_study.yaml").read_bytes(),
        "json": json.dumps(imported["document"]).encode(),
        "xlsm": (ROOT / "Coleta AHP.xlsm").read_bytes(),
    }[suffix]
    response = client.post(
        "/api/import", data={"file": (io.BytesIO(content), f"study.{suffix}")}, headers=HEADERS
    )
    assert response.status_code == 200, response.json
    if suffix == "json":
        assert response.json["document"]["source"] == imported["document"]["source"]
    else:
        assert response.json["document"]["source"]["filename"] == "study." + suffix


def test_bad_uploads_return_actionable_errors(client):
    for content, filename in [
        (b"bad", "study.json"),
        (b"version: 1\nversion: 2", "study.yaml"),
        (b"bad", "study.exe"),
        (b"bad", "study.xlsx"),
    ]:
        response = client.post(
            "/api/import", data={"file": (io.BytesIO(content), filename)}, headers=HEADERS
        )
        assert response.status_code == 400
        assert response.json["error"]


def test_complete_documents_are_calculated_once_per_response(client, imported, monkeypatch):
    """Decode, revision and persistence validate without rerunning sensitivities."""
    from ahp_maize import scenarios

    actual_evaluate = scenarios.evaluate
    calls = []

    def evaluate(*args, **kwargs):
        calls.append(1)
        return actual_evaluate(*args, **kwargs)

    monkeypatch.setattr(scenarios, "evaluate", evaluate)
    response = client.post("/api/calculate", json=body(imported), headers=HEADERS)
    assert response.status_code == 200, response.json
    assert len(calls) == 1
    document = response.json["document"]
    calls.clear()
    response = client.post("/api/save", json={"document": document}, headers=HEADERS)
    assert response.status_code == 200
    assert calls == []
    response = client.get(f"/api/scenarios/{document['id']}")
    assert response.status_code == 200
    assert len(calls) == 1
    calls.clear()
    assert client.get("/api/bootstrap").status_code == 200
    assert calls == []


def test_static_modules_and_primary_sections(client):
    page = client.get("/").text
    assert 'type="module"' in page
    assert page.count("data-page=") == 3
    for module in [
        "api",
        "state",
        "ui",
        "charts",
        "study",
        "collection",
        "simulation",
        "results",
        "versions",
    ]:
        response = client.get(f"/assets/{module}.js")
        assert response.status_code == 200
        assert "javascript" in response.content_type


def test_default_start_is_empty_and_requires_manual_definition(client):
    bootstrap = client.get("/api/bootstrap").json
    assert bootstrap["definition"] is None
    assert bootstrap["studies"] == []
    assert bootstrap["saved"] == []
    assert bootstrap["setups"] == []
    response = client.post("/api/new", json={}, headers=HEADERS)
    assert response.status_code == 400
    assert client.get("/api/bootstrap").json["studies"] == []


def test_import_preserves_published_study_and_reports_unknown_classification(client, tmp_path):
    from openpyxl import load_workbook

    source = ROOT / "Coleta AHP.xlsm"
    if not source.exists():
        pytest.skip("Fonte não distribuída")
    original = source.read_bytes()
    book = load_workbook(source, data_only=True)
    book["Dados"]["D28"] = "Estudo publicado"
    path = tmp_path / "coleta.xlsx"
    book.save(path)
    response = client.post("/api/import", headers=HEADERS, data={"file": (io.BytesIO(path.read_bytes()), path.name)})
    assert response.status_code == 200, response.json
    entry = next(r for r in response.json["sources"] if r["key"] == "A3/S42")
    assert entry["classification"] == "Estudo publicado"
    assert entry["classification_cell"] == "Dados!D28"
    book["Dados"]["D28"] = "Categoria desconhecida"
    book.save(path)
    book.close()
    response = client.post("/api/import", headers=HEADERS, data={"file": (io.BytesIO(path.read_bytes()), path.name)})
    assert response.status_code == 400
    assert all(text in response.json["error"] for text in ["Dados!D28", "A3/S42", "Categoria desconhecida", "Opções aceitas", "Estudo publicado"])
    assert source.read_bytes() == original

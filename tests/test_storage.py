"""SQLite e coleta HTTP sem Excel/YAML, com retomada e controle de concorrência."""

import copy
import sqlite3

import pytest

from ahp_maize import scenarios
from study_factory import study_definition
from ahp_maize.storage import StudyStore, ConflictError
from ahp_maize.web import create_app

HEADERS = {"X-AHP-Client": "web"}


def definition():
    d = study_definition()
    d["title"] = "Seleção de equipamento"
    d["objective"] = "Comparar opções para o laboratório"
    d["responsible"] = "Pesquisadora"
    d["questions"] = [{"id": "local", "label": "Local", "type": "text", "required": True}]
    return d


def body(snapshot):
    doc = snapshot["document"]
    return dict(
        document=doc,
        storage=snapshot["storage"],
        questions=snapshot["questions"],
        performance=doc["data"]["performance"],
        weights=doc["weights"],
        limits=snapshot["config"]["eligibility"],
        mode=doc["mode"],
        name=doc["name"],
        reason="Coleta direta",
        answers={},
        provenance={},
        documentary_reviews={},
        dirty=True,
    )


def test_create_autosave_restart_calculate_without_any_yaml(tmp_path, monkeypatch):
    from ahp_maize import config

    monkeypatch.setattr(
        config, "read_yaml", lambda *args: pytest.fail("Fluxo genérico não deve ler YAML")
    )
    app = create_app(tmp_path)
    client = app.test_client()
    snapshot = client.post("/api/new", json={"definition": definition()}, headers=HEADERS).json
    assert snapshot["storage"]["revision"] == 0
    request = body(snapshot)
    request["answers"] = {"local": "Laboratório"}
    request["performance"] = [[10, 20]]
    request["questions"][0][0].update(Escolha="A", Intensidade=3, Justificativa="Custo comparado")
    request["provenance"] = {
        "A1/S1": {"source": "Orçamento", "notes": "Condições iguais", "evidence": "Proposta 1"}
    }
    request["collection_state"] = {"step": "comparisons", "participant": 0, "question": 0}
    response = client.post("/api/autosave", json=request, headers=HEADERS)
    assert response.status_code == 200, response.json
    request["storage"] = response.json["storage"]
    client = create_app(tmp_path).test_client()
    restored = client.get(f"/api/studies/{request['storage']['workspace_id']}")
    assert restored.status_code == 200, restored.json
    assert restored.json["edit"]["answers"] == request["answers"]
    assert restored.json["edit"]["questions"][0][0]["Justificativa"] == "Custo comparado"
    assert restored.json["edit"]["provenance"] == request["provenance"]
    assert restored.json["result"] is None
    result = client.post("/api/calculate", json=request, headers=HEADERS)
    assert result.status_code == 200, result.json
    assert result.json["edit"] is None
    assert result.json["result"]["results"][-1]["priorities"] == pytest.approx([0.75, 0.25])
    version = result.json["document"]
    assert client.get(f"/api/scenarios/{version['id']}").json["document"] == version
    assert (tmp_path / "studies.sqlite3").is_file()
    assert len(client.get("/api/bootstrap").json["saved"]) == 1


def test_autosave_never_recalculates_and_stale_tab_cannot_overwrite(tmp_path, monkeypatch):
    client = create_app(tmp_path).test_client()
    snapshot = client.post("/api/new", json={"definition": definition()}, headers=HEADERS).json
    request = body(snapshot)
    monkeypatch.setattr(scenarios, "evaluate", lambda *args: pytest.fail("Autosave não calcula"))
    request["answers"] = {"local": "Primeira aba"}
    saved = client.post("/api/autosave", json=request, headers=HEADERS)
    assert saved.status_code == 200
    request["answers"] = {"local": "Aba desatualizada"}
    assert client.post("/api/autosave", json=request, headers=HEADERS).status_code == 409
    wid = snapshot["storage"]["workspace_id"]
    assert client.get(f"/api/studies/{wid}").json["edit"]["answers"]["local"] == "Primeira aba"
    assert client.post("/api/draft", json=request, headers=HEADERS).status_code == 409
    assert client.get("/api/bootstrap").json["saved"] == []


def test_immutable_versions_and_atomic_conflict(tmp_path):
    store = StudyStore(tmp_path / "test.sqlite3")
    doc = scenarios.new_study(definition())
    working = store.register(doc)
    store.save_version(doc)
    forged = copy.deepcopy(doc)
    forged["name"] = "Alteração silenciosa"
    with pytest.raises(ValueError, match="conteúdo diferente"):
        store.save_version(forged)
    store.autosave(working["storage"], doc["id"], {"name": "Coleta"})
    other = copy.deepcopy(doc)
    import uuid

    other["id"] = str(uuid.uuid4())
    with pytest.raises(ConflictError):
        store.finalize(working["storage"], doc["id"], other)
    with pytest.raises(KeyError):
        store.version(other["id"])
    assert store.version(doc["id"]) == doc


def test_json_migration_is_idempotent_and_preserves_original_bytes(tmp_path):
    source = tmp_path / "legacy"
    source.mkdir()
    doc = scenarios.new_study(definition())
    path = scenarios.save(doc, source)
    before = path.read_bytes()
    (source / "broken.json").write_text("broken")
    store = StudyStore(tmp_path / "test.sqlite3")
    for _ in range(2):
        warnings = store.migrate_legacy(source)
        assert len(warnings) == 1
        assert "broken.json" in warnings[0]
    assert path.read_bytes() == before
    assert store.version(doc["id"]) == doc
    assert len(store.listing()[0]) == 1
    assert len(store.listing()[1]) == 1
    with sqlite3.connect(store.path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_setup_drafts_resume_and_create_idempotently(tmp_path):
    client = create_app(tmp_path).test_client()
    partial = {"title": "Estudo incompleto", "step": 2}
    response = client.post("/api/setup", json={"payload": partial}, headers=HEADERS)
    setup = response.json["setup"]
    client = create_app(tmp_path).test_client()
    assert client.get(f"/api/setups/{setup['id']}").json["payload"] == partial
    updated = client.post(
        "/api/setup", json={"payload": dict(partial, step=3), "setup": setup}, headers=HEADERS
    )
    assert updated.status_code == 200
    assert (
        client.post(
            "/api/setup", json={"payload": partial, "setup": setup}, headers=HEADERS
        ).status_code
        == 409
    )
    request = {"definition": definition(), "setup": updated.json["setup"]}
    created = client.post("/api/new", json=request, headers=HEADERS)
    repeated = client.post("/api/new", json=request, headers=HEADERS)
    assert created.status_code == repeated.status_code == 200
    assert created.json["storage"]["workspace_id"] == repeated.json["storage"]["workspace_id"]
    assert client.get("/api/bootstrap").json["setups"] == []
    assert len(client.get("/api/bootstrap").json["studies"]) == 1


def test_invalid_builder_definition_never_creates_a_study(tmp_path):
    client = create_app(tmp_path).test_client()
    d = definition()
    d["criteria"][0]["indicators"][0]["unit"] = ""
    response = client.post("/api/new", json={"definition": d}, headers=HEADERS)
    assert response.status_code == 400
    assert client.get("/api/bootstrap").json["studies"] == []


def test_sqlite_failure_returns_500_without_advancing_revision(tmp_path, monkeypatch):
    app = create_app(tmp_path)
    client = app.test_client()
    snapshot = client.post("/api/new", json={"definition": definition()}, headers=HEADERS).json
    store = app.extensions["study_store"]
    save = store.autosave

    def unavailable(*args):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(store, "autosave", unavailable)
    response = client.post("/api/autosave", json=body(snapshot), headers=HEADERS)
    assert response.status_code == 500
    assert store.workspace(snapshot["storage"]["workspace_id"])["storage"]["revision"] == 0
    monkeypatch.setattr(store, "autosave", save)
    assert client.post("/api/autosave", json=body(snapshot), headers=HEADERS).status_code == 200


def test_generic_json_pipeline_uses_internal_defaults_without_yaml(tmp_path, monkeypatch):
    from ahp_maize import config, pipeline

    monkeypatch.setattr(config, "read_yaml", lambda *args: pytest.fail("YAML desnecessário"))
    monkeypatch.setattr(pipeline, "figures", lambda *args: None)
    doc = scenarios.new_study(definition())
    doc["data"]["collection_answers"] = {"local": "Laboratório"}
    doc["data"]["performance"] = [[10, 20]]
    doc["data"]["judgments"] = [[3]]
    doc["draft"] = False
    path = tmp_path / "exportado.json"
    path.write_text(scenarios.encode(doc))
    result = pipeline.run(path, tmp_path / "output", None)
    assert result["results"][-1]["priorities"] == pytest.approx([0.75, 0.25])


def test_scenario_list_distinguishes_simulation_and_later_edits(tmp_path):
    client = create_app(tmp_path).test_client()
    snapshot = client.post("/api/new", json={"definition": definition()}, headers=HEADERS).json
    listed = client.get("/api/bootstrap").json["studies"][0]
    assert not listed["has_result"]
    request = body(snapshot)
    request["answers"] = {"local": "Laboratório"}
    request["performance"] = [[10, 20]]
    request["questions"][0][0].update(Escolha="A", Intensidade=3)
    computed = client.post("/api/calculate", json=request, headers=HEADERS).json
    listed = client.get("/api/bootstrap").json["studies"][0]
    assert listed["has_result"] and not listed["pending"]
    assert listed["latest_version_id"] == computed["document"]["id"]
    progress = body(computed)
    progress["answers"] = computed["document"]["data"]["collection_answers"]
    progress.update(dirty=False, collection_state={"step": "review"})
    saved = client.post("/api/autosave", json=progress, headers=HEADERS)
    assert saved.status_code == 200
    listed = client.get("/api/bootstrap").json["studies"][0]
    assert listed["has_result"] and not listed["pending"]
    progress["storage"] = saved.json["storage"]
    progress["dirty"] = True
    progress["answers"] = {"local": "Novo contexto"}
    assert client.post("/api/autosave", json=progress, headers=HEADERS).status_code == 200
    listed = client.get("/api/bootstrap").json["studies"][0]
    assert listed["has_result"] and listed["pending"]
    reopened = client.get(f"/api/studies/{listed['id']}").json
    assert reopened["document"] == computed["document"]
    assert reopened["result"] == computed["result"]
    assert reopened["edit"]["answers"]["local"] == "Novo contexto"

"""SQLite e coleta HTTP sem Excel/YAML, com retomada e controle de concorrência."""

import copy
import sqlite3
import uuid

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


def test_delete_study_removes_linked_data_and_preserves_other_studies(tmp_path):
    app = create_app(tmp_path)
    client = app.test_client()
    store = app.extensions["study_store"]
    setup = store.save_setup({"title": "Cadastro vinculado"})
    doc = scenarios.new_study(definition())
    working = store.register(doc, setup)
    store.save_version(doc)
    revised = copy.deepcopy(doc)
    revised.update(id=str(uuid.uuid4()), parent_id=doc["id"])
    latest = store.finalize(working["storage"], doc["id"], revised)
    old_workspace = store.register(doc)
    other = store.register(scenarios.new_study(definition()))
    store.save_version(other["document"])
    unrelated_setup = store.save_setup({"title": "Preservar"})
    response = client.post(
        "/api/delete",
        json={
            "kind": "study",
            "id": latest["storage"]["workspace_id"],
            "updated_utc": latest["storage"]["updated_utc"],
        },
        headers=HEADERS,
    )
    assert response.status_code == 200, response.json
    assert set(response.json["deleted"]["workspaces"]) == {
        latest["storage"]["workspace_id"],
        old_workspace["storage"]["workspace_id"],
    }
    assert set(response.json["deleted"]["versions"]) == {doc["id"], revised["id"]}
    assert response.json["deleted"]["setups"] == [setup["id"]]
    assert store.workspace(other["storage"]["workspace_id"]) == other
    assert store.version(other["document"]["id"]) == other["document"]
    assert store.setup(unrelated_setup["id"])["payload"] == {"title": "Preservar"}
    assert client.post("/api/save", json={"document": revised}, headers=HEADERS).status_code == 409
    assert client.get(f"/api/studies/{latest['storage']['workspace_id']}").status_code == 404
    with sqlite3.connect(store.path) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    restarted = create_app(tmp_path).test_client().get("/api/bootstrap").json
    assert len(restarted["studies"]) == len(restarted["saved"]) == len(restarted["setups"]) == 1


def test_delete_historical_version_and_legacy_restart_do_not_restore_it(tmp_path):
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    doc = scenarios.new_study(definition())
    path = scenarios.save(doc, legacy)
    original = path.read_bytes()
    store = StudyStore(tmp_path / "test.sqlite3")
    assert store.migrate_legacy(legacy) == []
    working = store.workspace(store.listing()[0][0]["id"])
    with pytest.raises(ConflictError, match="aberta"):
        store.delete("version", doc["id"], doc["created_utc"])
    revised = copy.deepcopy(doc)
    revised.update(id=str(uuid.uuid4()), parent_id=doc["id"])
    latest = store.finalize(working["storage"], doc["id"], revised)
    removed = store.delete("version", doc["id"], doc["created_utc"])
    assert removed == {"versions": [doc["id"]], "workspaces": [], "setups": []}
    assert store.version(revised["id"]) == revised
    assert store.workspace(latest["storage"]["workspace_id"]) == latest
    assert store.migrate_legacy(legacy) == []
    assert path.read_bytes() == original
    with pytest.raises(KeyError):
        store.version(doc["id"])
    scenarios.save(revised, legacy)
    store.delete("study", latest["storage"]["workspace_id"], latest["storage"]["updated_utc"])
    store = StudyStore(store.path)
    assert store.migrate_legacy(legacy) == []
    assert store.listing() == ([], [])
    assert path.read_bytes() == original


def test_delete_setup_and_conflicts_preserve_data(tmp_path):
    store = StudyStore(tmp_path / "test.sqlite3")
    setup = store.save_setup({"title": "Rascunho"})
    original = store.setups()[0]
    store.save_setup({"title": "Editado"}, setup)
    with pytest.raises(ConflictError):
        store.delete("setup", setup["id"], original["updated_utc"])
    current = store.setups()[0]
    assert store.delete("setup", setup["id"], current["updated_utc"])["setups"] == [setup["id"]]
    assert store.setups() == []
    with pytest.raises(ConflictError):
        store.save_setup({"title": "Aba antiga"}, setup)
    doc = scenarios.new_study(definition())
    working = store.register(doc)
    store.autosave(working["storage"], doc["id"], {"name": "Alterado em outra aba"})
    with pytest.raises(ConflictError):
        store.delete("study", working["storage"]["workspace_id"], working["storage"]["updated_utc"])
    assert (
        store.workspace(working["storage"]["workspace_id"])["edit"]["name"]
        == "Alterado em outra aba"
    )


def test_delete_failure_rolls_back_dependents_and_tombstones(tmp_path):
    store = StudyStore(tmp_path / "test.sqlite3")
    doc = scenarios.new_study(definition())
    setup = store.save_setup({"title": "Vinculado"})
    working = store.register(doc, setup)
    store.save_version(doc)
    with store.connection() as db:
        db.execute(
            "CREATE TRIGGER fail_delete BEFORE DELETE ON studies BEGIN SELECT RAISE(ABORT, 'disk failure'); END"
        )
    with pytest.raises(sqlite3.IntegrityError, match="disk failure"):
        store.delete("study", working["storage"]["workspace_id"], working["storage"]["updated_utc"])
    assert store.workspace(working["storage"]["workspace_id"]) == working
    assert store.version(doc["id"]) == doc
    with store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM deleted_documents").fetchone()[0] == 0
        assert (
            db.execute(
                "SELECT workspace_id FROM setup_drafts WHERE id=?", (setup["id"],)
            ).fetchone()[0]
            == working["storage"]["workspace_id"]
        )


def test_delete_http_boundary_and_missing_items(tmp_path):
    app = create_app(tmp_path)
    client = app.test_client()
    setup = client.post("/api/setup", json={"payload": {"title": "Teste"}}, headers=HEADERS).json
    entry = client.get("/api/bootstrap").json["setups"][0]
    request = {"kind": "setup", "id": setup["setup"]["id"], "updated_utc": entry["updated_utc"]}
    assert client.post("/api/delete", json=request).status_code == 403
    assert (
        client.post(
            "/api/delete", json=request, headers={**HEADERS, "Origin": "https://other.example"}
        ).status_code
        == 403
    )
    assert (
        client.post("/api/delete", json={**request, "id": "invalid"}, headers=HEADERS).status_code
        == 404
    )
    assert (
        client.post("/api/delete", json={**request, "kind": "unknown"}, headers=HEADERS).status_code
        == 400
    )
    assert (
        client.post(
            "/api/delete", json={**request, "updated_utc": None}, headers=HEADERS
        ).status_code
        == 409
    )
    assert client.post("/api/delete", json=request, headers=HEADERS).status_code == 200
    assert client.post("/api/delete", json=request, headers=HEADERS).status_code == 404

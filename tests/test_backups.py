"""Backup completo, retomada e restauração atômica sem sobrescrita."""

import copy
import io
import json
import uuid

import pytest

from ahp_maize import scenarios
from ahp_maize.storage import now
from ahp_maize.web import create_app
from study_factory import study_definition

HEADERS = {"X-AHP-Client": "web"}


def restore(client, backup):
    return client.post(
        "/api/restore", headers=HEADERS,
        data={"file": (io.BytesIO(json.dumps(backup).encode()), "biblioteca.ahp-backup.json")},
    )


@pytest.fixture
def library(tmp_path):
    app = create_app(tmp_path / "source")
    client = app.test_client()
    snapshot = client.post("/api/new", json={"definition": study_definition()}, headers=HEADERS).json
    request = dict(
        document=snapshot["document"], storage=snapshot["storage"],
        questions=snapshot["questions"], performance=[[10, 20]], weights=[1], limits={},
        mode="recorded", name="Cenário salvo", reason="Coleta", answers={},
        provenance={"A1/S1": {"source": "Fonte original", "notes": "Observação", "evidence": "Documento"}},
        documentary_reviews={}, dirty=True,
    )
    request["questions"][0][0].update(Escolha="A", Intensidade=3, Justificativa="Resposta original")
    response = client.post("/api/calculate", json=request, headers=HEADERS)
    assert response.status_code == 200, response.json
    snapshot = response.json
    request.update(document=snapshot["document"], storage=snapshot["storage"])
    request["questions"][0][0]["Justificativa"] = "Edição posterior ainda sem simulação"
    request["collection_state"] = {"step": "comparisons", "question": 0, "participant": 0}
    assert client.post("/api/autosave", json=request, headers=HEADERS).status_code == 200
    assert client.post("/api/setup", json={"payload": {"title": "Cadastro incompleto"}}, headers=HEADERS).status_code == 200
    store = app.extensions["study_store"]
    deleted = scenarios.new_study(study_definition())
    store.save_version(deleted)
    store.delete("version", deleted["id"], deleted["created_utc"])
    return app, client, snapshot


def test_complete_backup_restores_edits_versions_setups_and_tombstones(tmp_path, library):
    app, client, snapshot = library
    response = client.get("/api/backup")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.headers["Cache-Control"] == "no-store"
    backup = response.json
    assert backup["tables"] == app.extensions["study_store"].backup()["tables"]
    target_app = create_app(tmp_path / "target")
    target = target_app.test_client()
    unrelated = target.post("/api/new", json={"definition": study_definition()}, headers=HEADERS).json
    response = restore(target, backup)
    assert response.status_code == 200, response.json
    assert response.json["restored"]["versions"] == 1
    assert response.json["restored"]["deleted_documents"] == 1
    target = create_app(tmp_path / "target").test_client()
    restored = target.get(f"/api/studies/{snapshot['storage']['workspace_id']}").json
    assert restored["document"] == snapshot["document"]
    assert restored["edit"]["questions"][0][0]["Justificativa"] == "Edição posterior ainda sem simulação"
    assert restored["edit"]["provenance"]["A1/S1"]["evidence"] == "Documento"
    assert target.get(f"/api/studies/{unrelated['storage']['workspace_id']}").json["document"] == unrelated["document"]
    assert target.get("/api/bootstrap").json["setups"][0]["title"] == "Cadastro incompleto"
    assert not any(restore(target, backup).json["restored"].values())


def test_backup_reads_committed_wal_and_excludes_uncommitted_work(tmp_path):
    app = create_app(tmp_path)
    store = app.extensions["study_store"]
    with store.connection() as db:
        identifier = str(uuid.uuid4())
        db.execute("INSERT INTO studies VALUES (?,?,?)", (identifier, "Já confirmado", now()))
        db.commit()
        db.execute("INSERT INTO studies VALUES (?,?,?)", (str(uuid.uuid4()), "Ainda não confirmado", now()))
        backup = app.test_client().get("/api/backup").json
        assert [row["title"] for row in backup["tables"]["studies"]] == ["Já confirmado"]
        db.rollback()


def test_restore_conflict_rolls_back_every_insert(tmp_path, library):
    _, source, snapshot = library
    target_app = create_app(tmp_path / "target")
    target = target_app.test_client()
    backup = source.get("/api/backup").json
    assert restore(target, backup).status_code == 200
    store = target_app.extensions["study_store"]
    workspace = store.workspace(snapshot["storage"]["workspace_id"])
    store.autosave(workspace["storage"], workspace["document"]["id"], {"name": "Edição local mais recente"})
    before = store.backup()["tables"]
    backup["tables"]["studies"].insert(0, {"id": str(uuid.uuid4()), "title": "Não deve entrar", "created_utc": now()})
    assert restore(target, backup).status_code == 409
    assert store.backup()["tables"] == before


@pytest.mark.parametrize("invalid", ["format", "schema", "document", "edits", "links", "duplicate"])
def test_invalid_backup_is_atomic_and_actionable(tmp_path, library, invalid):
    _, source, _ = library
    backup = copy.deepcopy(source.get("/api/backup").json)
    if invalid == "format":
        backup["format"] = "scenario"
    elif invalid == "schema":
        backup["schema_version"] = 999
    elif invalid == "document":
        backup["tables"]["versions"][0]["document"] = "{}"
    elif invalid == "edits":
        backup["tables"]["workspaces"][0]["edits"] = json.dumps({"weights": [-1]})
    elif invalid == "links":
        backup["tables"]["workspaces"][0]["study_id"] = str(uuid.uuid4())
    else:
        backup["tables"]["versions"].append(copy.deepcopy(backup["tables"]["versions"][0]))
    app = create_app(tmp_path / "target")
    store = app.extensions["study_store"]
    before = store.backup()["tables"]
    response = restore(app.test_client(), backup)
    assert response.status_code == 400, response.json
    assert response.json["error"]
    assert store.backup()["tables"] == before


def test_restore_cannot_resurrect_deleted_study(tmp_path, library):
    _, source, snapshot = library
    backup = source.get("/api/backup").json
    app = create_app(tmp_path / "target")
    target = app.test_client()
    assert restore(target, backup).status_code == 200
    store = app.extensions["study_store"]
    workspace = store.workspace(snapshot["storage"]["workspace_id"])
    store.delete("study", workspace["storage"]["workspace_id"], workspace["storage"]["updated_utc"])
    before = store.backup()["tables"]
    assert restore(target, backup).status_code == 409
    assert store.backup()["tables"] == before


def test_restore_rejects_bad_file_and_requires_app_header(tmp_path):
    client = create_app(tmp_path).test_client()
    assert client.post("/api/restore").status_code == 403
    response = client.post("/api/restore", headers=HEADERS, data={"file": (io.BytesIO(b"not-json"), "bad.json")})
    assert response.status_code == 400
    assert client.post("/api/restore", headers=HEADERS).status_code == 400

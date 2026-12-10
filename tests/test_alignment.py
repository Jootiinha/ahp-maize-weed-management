"""Regressões do alinhamento entre coleta, cenários e afirmações do manuscrito."""

import copy
import importlib.util
import json
from datetime import date

import numpy as np
import pytest

from ahp_maize.config import ROOT
from ahp_maize.definition import load_definition, compile_definition
from ahp_maize.provenance import source_entries, review_rows, validate_reviews
from ahp_maize.scenarios import (
    import_workbook,
    configuration,
    calculate,
    new_study,
    revise,
    draft_revision,
    update_collection_definition,
    encode,
    decode,
)
from ahp_maize.web import create_app, present


@pytest.fixture
def original():
    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Fonte primária não distribuída")
    return import_workbook(path)


def request_body(snapshot):
    return json.loads(
        json.dumps(
            {
                "document": snapshot["document"],
                "questions": snapshot["questions"],
                "performance": snapshot["document"]["data"]["performance"],
                "weights": snapshot["document"]["weights"],
                "limits": snapshot["config"]["eligibility"],
                "mode": "recorded",
                "name": "Validação",
                "reason": "Teste de alinhamento",
                "answers": snapshot["document"]["data"].get("collection_answers", {}),
            }
        )
    )


def test_new_maize_collection_keeps_limits_and_full_context(original):
    definition = load_definition(ROOT / "questionario.yaml")
    doc = new_study(definition)
    assert configuration(doc)["eligibility"] == {"min_control": 80, "max_damage": 10}
    assert len(definition["questions"]) == 23
    assert len(original["data"]["collection_answers"]) == 23
    assert original["data"]["collection_answers"]["espacamento"] == 0.45
    assert original["data"]["collection_answers"]["estrutura_aceita"] is True
    assert not any("fiscal" in q["label"].lower() for q in definition["questions"])
    # New collection remains separate from editorial authorization for the reference article.
    assert doc["data"]["study"]["profile"] == "generic"
    doc["data"]["performance"] = copy.deepcopy(original["data"]["performance"])
    doc["data"]["performance"][3][3] = 70
    doc["data"]["judgments"] = copy.deepcopy(original["data"]["judgments"])
    doc["data"]["collection_answers"] = copy.deepcopy(original["data"]["collection_answers"])
    doc["data"]["sources"] = copy.deepcopy(original["data"]["sources"])
    doc["draft"] = False
    result = calculate(doc)
    assert not result["eligible"][3]
    assert sum(result["results"][-1]["priorities"]) == pytest.approx(1)


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(eligibility={"min_control": 80}),
        lambda d: d.update(eligibility={"min_control": 101, "max_damage": 10}),
        lambda d: d["criteria"][2]["indicators"][0].update(unit="kg"),
    ],
)
def test_invalid_agronomic_rules_are_rejected(change):
    definition = load_definition(ROOT / "questionario.yaml")
    change(definition)
    with pytest.raises(ValueError):
        compile_definition(definition)


def test_generic_without_filters_does_not_claim_agronomic_validation():
    doc = new_study(load_definition(ROOT / "examples/questionario_equipamentos.yaml"))
    doc["draft"] = False
    doc["data"]["performance"] = [[10.0, 20.0, 30.0]] * 4
    doc["data"]["judgments"] = [[1.0] * 16] * 2
    doc["data"]["collection_answers"] = {"local": "Teste", "finalidade": "Ampliação"}
    assert any("não avaliada" in w for w in calculate(doc)["warnings"])


def test_provenance_required_partial_allowed_and_original_immutable(original):
    doc = copy.deepcopy(original)
    doc["data"]["sources"] = []
    with pytest.raises(ValueError, match="Origem obrigatória"):
        calculate(doc)
    draft = draft_revision(doc, doc["data"]["judgments"], doc["data"]["collection_answers"], {})
    assert decode(encode(draft))["draft"]
    original_sources = copy.deepcopy(original["data"]["sources"])
    child = revise(
        original,
        original["data"]["performance"],
        original["data"]["judgments"],
        original["weights"],
        configuration(original)["eligibility"],
        "recorded",
        "Fonte documentada",
        "Revisão de origem",
        provenance={
            "A4/S31": {
                "classification": "Observação de campo informada",
                "source": "Relato identificado para teste",
                "notes": "Sem protocolo experimental disponibilizado",
                "evidence": "Identificador de teste",
            },
        },
    )
    assert child["data"]["sources"] == original_sources
    assert (
        source_entries(child["data"], configuration(child))[-4]["classification"]
        == "Observação de campo informada"
    )
    assert any(c["field"] == "indicator_provenance" for c in child["changes"])
    assert len(review_rows(child["data"])) == 5
    assert all(r["status"] == "pending" for r in review_rows(child["data"]))


def test_documentary_reconciliation_never_auto_resolves(original):
    data = copy.deepcopy(original["data"])
    assert len(review_rows(data)) == 5
    assert (
        next(r for r in review_rows(data) if r["id"] == "robot-S31")["source_location"]
        == "Dados!D32"
    )
    identifier = review_rows(data)[0]["id"]
    data["documentary_reviews"] = {identifier: {"status": "documented"}}
    with pytest.raises(ValueError, match="evidência"):
        validate_reviews(data)
    data["documentary_reviews"][identifier].update(
        decision="Preservar origem computacional e registrar validação posterior relatada",
        reviewer="Responsável de teste",
        date=date.today().isoformat(),
        evidence="Registro sintético de teste; não é evidência da pesquisa",
    )
    validate_reviews(data)
    assert review_rows(data)[0]["status"] == "documented"
    assert all(r["status"] == "pending" for r in review_rows(data)[1:])
    assert data["sources"] == original["data"]["sources"]
    assert data["judgment_records"] == original["data"]["judgment_records"]


def test_semantic_guard_detects_criterion_reversal_and_unequal_weights(original):
    config = configuration(original)
    q = copy.deepcopy(original["data"]["judgments"])
    for row in q:
        row[:6] = [1 / 4, 1 / 2, 2, 2, 8, 4]
    changed = revise(
        original,
        original["data"]["performance"],
        q,
        original["weights"],
        config["eligibility"],
        "recorded",
        "Critérios",
        "Teste de regressão",
    )
    result = calculate(changed)
    assert result["results"][-1]["criteria"][1] == pytest.approx(0.5333333333)
    assert any("criteria_order" in w for w in result["warnings"])
    weighted = copy.deepcopy(original)
    weighted["weights"] = [1, 2, 1]
    assert any("equal_participant_weights" in w for w in calculate(weighted)["warnings"])


def test_legacy_update_is_explicit_versioned_and_keeps_judgments(original):
    legacy = copy.deepcopy(original)
    legacy["data"]["definition"]["questions"] = legacy["data"]["definition"]["questions"][:3]
    legacy["data"]["definition"].pop("eligibility")
    legacy["data"]["definition"].pop("provenance")
    legacy["data"]["study"]["eligibility"] = {}
    legacy["data"]["eligibility_limits"] = {}
    legacy["data"]["collection_answers"] = {
        k: v
        for k, v in legacy["data"]["collection_answers"].items()
        if k in ["area_milho", "plantio", "daninhas"]
    }
    before = encode(legacy)
    target = load_definition(ROOT / "questionario.yaml")
    updated = update_collection_definition(legacy, target, "Atualizar coleta")
    assert encode(legacy) == before
    assert updated["parent_id"] == legacy["id"]
    assert configuration(updated)["eligibility"] == {"min_control": 80, "max_damage": 10}
    assert len(updated["data"]["collection_answers"]) >= 22
    assert updated["data"]["judgments"] == original["data"]["judgments"]
    assert updated["data"]["sources"] == original["data"]["sources"]


def test_http_provenance_reviews_and_legacy_adoption(tmp_path, original):
    client = create_app(tmp_path / "saved").test_client()
    headers = {"X-AHP-Client": "web"}
    snapshot = present(original)
    body = request_body(snapshot)
    body["documentary_reviews"] = {"robot-S31": {"status": "documented"}}
    response = client.post("/api/draft", json=body, headers=headers)
    assert response.status_code == 400
    assert not list((tmp_path / "saved").glob("*.json"))
    body["documentary_reviews"] = {
        "robot-S31": {"status": "pending", "notes": "Aguardando registro"}
    }
    body["provenance"] = {"A4/S31": {"evidence": "Identificador para teste"}}
    response = client.post("/api/draft", json=body, headers=headers)
    assert response.status_code == 200, response.json
    assert (
        response.json["document"]["data"]["documentary_reviews"]["robot-S31"]["notes"]
        == "Aguardando registro"
    )
    assert response.json["sources"][-4]["evidence"] == "Identificador para teste"
    store = client.application.extensions["study_store"]
    saved_id = response.json["document"]["id"]
    saved_bytes = encode(store.version(saved_id))
    assert (
        client.post(
            "/api/save", json={"document": response.json["document"]}, headers=headers
        ).status_code
        == 200
    )
    assert (
        encode(store.version(saved_id)) == saved_bytes
    )  # JSON key order must not rewrite a revision.
    body = request_body(response.json)
    body.update(collection_reason="Adotar formulário completo", dirty=False)
    adopted = client.post("/api/collection-definition", json=body, headers=headers)
    assert adopted.status_code == 200, adopted.json
    assert len(adopted.json["config"]["definition"]["questions"]) == 23


def test_changed_source_blocks_regular_article_but_preserves_exports(
    tmp_path, monkeypatch, original
):
    import ahp_maize.pipeline as pipeline

    monkeypatch.setattr(pipeline, "figures", lambda *args: None)
    path = tmp_path / "scenario.json"
    path.write_text(encode(original))
    paper = tmp_path / "paper"
    pipeline.run(path, tmp_path / "outputs", ROOT / "config/study.yaml", latex=paper / "generated")
    review = json.loads((paper / "generated/review.json").read_text())
    assert review["semantic_blocked"]
    assert any("Fonte diferente" in w for w in review["semantic_alerts"])
    assert len(review["documentary_review"]) == 5
    assert (tmp_path / "outputs/tables/sources.csv").is_file()
    assert (tmp_path / "outputs/tables/documentary_review.csv").is_file()
    spec = importlib.util.spec_from_file_location("paper_compiler", ROOT / "scripts/build_paper.py")
    compiler = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compiler)
    monkeypatch.setattr(compiler, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="referência editorial"):
        compiler.build()
    values = json.loads((tmp_path / "outputs/reports/results.json").read_text())
    np.testing.assert_allclose(
        values["results"][-1]["priorities"], calculate(original)["results"][-1]["priorities"]
    )


def test_changed_settings_block_article_even_with_same_workbook(tmp_path, monkeypatch):
    import yaml
    import ahp_maize.pipeline as pipeline
    from ahp_maize.config import read_yaml

    if not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte primária não distribuída")
    settings = read_yaml(ROOT / "config/study.yaml")
    settings["sensitivity"]["points"] = 3
    path = tmp_path / "settings.yaml"
    path.write_text(yaml.safe_dump(settings))
    monkeypatch.setattr(pipeline, "figures", lambda *args: None)
    pipeline.run(ROOT / "Coleta AHP.xlsm", tmp_path / "out", path, latex=tmp_path / "latex")
    review = json.loads((tmp_path / "latex/review.json").read_text())
    assert review["semantic_blocked"]
    assert any("Premissas/configuração" in w for w in review["semantic_alerts"])
    assert not any("Fonte diferente" in w for w in review["semantic_alerts"])


def test_required_context_is_checked_by_cli_and_scenarios(original, tmp_path, monkeypatch):
    import ahp_maize.pipeline as pipeline

    doc = copy.deepcopy(original)
    doc["data"]["collection_answers"].pop("janela_inicio")
    with pytest.raises(ValueError, match="obrigatória"):
        calculate(doc)
    monkeypatch.setattr(pipeline, "read_excel", lambda *args: doc["data"])
    with pytest.raises(ValueError, match="obrigatória"):
        pipeline.run(ROOT / "Coleta AHP.xlsm", tmp_path / "out", ROOT / "config/study.yaml")


def test_numeric_engine_is_independent_of_manuscript_rules(original, monkeypatch):
    from ahp_maize import editorial
    from ahp_maize.analysis import evaluate

    def manuscript_must_not_run(*args, **kwargs):
        raise AssertionError("O motor numérico chamou regras do manuscrito")

    monkeypatch.setattr(editorial, "semantic_checks", manuscript_must_not_run)
    result = evaluate(
        original["data"], configuration(original), original["mode"], original["weights"]
    )
    np.testing.assert_allclose(
        result["results"][-1]["priorities"],
        [0.1813411433, 0.1560860130, 0.3366815160, 0.3258913278],
        atol=1e-9,
    )
    # The application still applies editorial rules at its own entry point.
    with pytest.raises(AssertionError, match="manuscrito"):
        calculate(original)

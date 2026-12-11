"""Renderização dos módulos reais; Node é opcional e não faz parte do runtime."""

import json
import copy
import shutil
import subprocess
from pathlib import Path

import pytest

from ahp_maize.web import create_app
from study_factory import study_definition

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ausente; runtime web não exige Node")
@pytest.mark.parametrize("source", ["new", "import"])
def test_frontend_views_with_real_http_snapshot(tmp_path, source):
    if source == "import" and not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte primária não distribuída")
    client = create_app(data_directory=tmp_path).test_client()
    response = client.post(
        f"/api/{source}",
        json={"definition": study_definition()} if source == "new" else {"project": True},
        headers={"X-AHP-Client": "web"},
    )
    assert response.status_code == 200, response.json
    process = subprocess.run(
        ["node", "--experimental-default-type=module", str(ROOT / "tests/frontend.mjs")],
        input=json.dumps(response.json),
        text=True,
        capture_output=True,
        cwd=ROOT,
    )
    assert process.returncode == 0, process.stdout + process.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ausente")
def test_autosave_concurrency_recovery_and_http_failures():
    process = subprocess.run(
        ["node", "--experimental-default-type=module", "--test", str(ROOT / "tests/autosave.mjs")],
        text=True,
        capture_output=True,
        cwd=ROOT,
        timeout=30,
    )
    assert process.returncode == 0, process.stdout + process.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ausente")
def test_review_views_with_real_inconsistent_matrices(tmp_path):
    definition = study_definition()
    definition["participants"].append({"id": "P2", "label": "Participante 2", "weight": 2})
    definition["alternatives"].append({"id": "A3", "label": "Alternativa 3"})
    original = copy.deepcopy(definition["criteria"][0])
    for i in [2, 3]:
        criterion = copy.deepcopy(original)
        criterion.update(id=f"C{i}", label=f"Critério {i}")
        criterion["indicators"][0].update(id=f"S{i}", label=f"Indicador {i}")
        definition["criteria"].append(criterion)
    definition["questions"] = [
        {"id": "flag", "label": "Confirmado?", "type": "boolean", "required": True},
        {"id": "count", "label": "Quantidade", "type": "number", "required": True},
    ]
    definition["provenance"] = {"required": True, "classifications": ["Estudo publicado"]}
    client = create_app(data_directory=tmp_path).test_client()
    draft = client.post("/api/new", json={"definition": definition}, headers={"X-AHP-Client": "web"}).json
    body = dict(
        document=draft["document"], storage=draft["storage"], questions=copy.deepcopy(draft["questions"]),
        performance=[[1, 2, 3], [2, 3, 4], [3, 4, 5]], weights=[1, 2], limits={},
        mode="recorded", name="Coleta de revisão", reason="Comparar julgamentos inconsistentes",
        answers={"flag": False, "count": 0},
        provenance={row["key"]: {"classification": "Estudo publicado", "source": "Fonte de teste", "notes": "Premissa de teste"} for row in draft["sources"]},
    )
    for rows in body["questions"]:
        for i, row in enumerate(rows):
            row.update(Escolha="B" if i % 3 == 1 else "A", Intensidade=9, Justificativa="Preservar justificativa")
    response = client.post("/api/calculate", json=body, headers={"X-AHP-Client": "web"})
    assert response.status_code == 200, response.json
    recorded = response.json
    body.update(document=recorded["document"], storage=recorded["storage"], mode="computed")
    response = client.post("/api/calculate", json=body, headers={"X-AHP-Client": "web"})
    assert response.status_code == 200, response.json
    process = subprocess.run(
        ["node", "--experimental-default-type=module", str(ROOT / "tests/review.mjs")],
        input=json.dumps({"draft": draft, "recorded": recorded, "computed": response.json}),
        text=True, capture_output=True, cwd=ROOT, timeout=30,
    )
    assert process.returncode == 0, process.stdout + process.stderr

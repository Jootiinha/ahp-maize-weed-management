"""Renderização dos módulos reais; Node é opcional e não faz parte do runtime."""

import json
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

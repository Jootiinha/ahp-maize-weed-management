from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_interface_import_simulate_and_reload(tmp_path, monkeypatch):
    if not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte não distribuída")
    import ahp_maize.scenarios as scenarios

    # Storage is redirected so UI verification cannot create study revisions in the repository.
    real_save = scenarios.save
    monkeypatch.setattr(scenarios, "save", lambda doc: real_save(doc, tmp_path))
    monkeypatch.setattr(scenarios, "read_saved", lambda: list(tmp_path.glob("*.json")))
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    next(b for b in at.button if b.label == "Importar planilha do projeto").click().run()
    assert not at.exception
    assert at.session_state["document"]["mode"] == "recorded"
    next(w for w in at.text_input if w.label == "Nome do cenário").set_value("Operação simulada")
    next(w for w in at.text_area if w.label == "Motivo e premissas da simulação").set_value(
        "Explorar pesos"
    )
    next(w for w in at.number_input if w.label == "Henrique").set_value(2.0)
    next(b for b in at.button if b.label == "Calcular cenário").click().run()
    assert not at.exception
    child = at.session_state["candidate"]
    assert child["weights"] == [1.0, 2.0, 1.0]
    next(b for b in at.button if b.label == "Salvar versão local").click().run()
    assert not at.exception
    assert len(list(tmp_path.glob("*.json"))) == 1
    next(b for b in at.button if b.label == "Usar este cenário como nova referência").click().run()
    assert at.session_state["document"]["name"] == "Operação simulada"
    assert not at.exception

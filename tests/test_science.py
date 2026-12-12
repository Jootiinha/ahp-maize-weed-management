from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
import pytest
from openpyxl import load_workbook
from ahp_maize.config import ROOT, load_config
from ahp_maize.pairwise import matrix, convert
from ahp_maize.priorities import principal
from ahp_maize.consistency import consistency
from ahp_maize.aggregation import aggregate
from ahp_maize.excel_reader import read_excel
from ahp_maize.pipeline import run
from ahp_maize.validation import number, saaty
from ahp_maize.sensitivity import criteria_sensitivity
from ahp_maize.latex_export import semantic_checks
from workbook_factory import create


@pytest.fixture
def workbook(tmp_path):
    p = tmp_path / "synthetic.xlsx"
    create(p)
    return p


def test_exact_consistent_matrix():
    w = np.array([1, 2, 3, 4.0])
    a = w[:, None] / w
    eigen, p = principal(a)
    assert eigen == pytest.approx(4)
    assert p == pytest.approx(w / w.sum())
    assert consistency(a)["cr"] < 1e-12
    assert np.allclose(matrix(4, [a[i, j] for i in range(4) for j in range(i + 1, 4)]), a)


def test_inconsistent_matrix():
    a = matrix(4, [9, 1 / 9, 9, 9, 1 / 9, 9])
    assert consistency(a)["cr"] > 0.1
    assert consistency(matrix(2, [9]))["by_construction"]


@pytest.mark.parametrize(
    "values,ordinal",
    [
        ([0, 0, 1.1, 0], True),
        ([0, 0, 0, 0], True),
        ([2, 2, 2, 2], False),
        ([1, 10, 100, 1000], False),
    ],
)
def test_conversion(values, ordinal):
    a = convert(values, ordinal=ordinal)
    assert np.allclose(a * a.T, 1)
    assert a.min() >= 1 / 9 and a.max() <= 9
    if len(set(values)) == 1:
        assert np.all(a == 1)


def test_errors():
    with pytest.raises(ValueError):
        convert([0, 1, 2, 3])
    with pytest.raises(ValueError):
        matrix(4, [1])
    with pytest.raises(ValueError):
        saaty(1.5)
    with pytest.raises(ValueError):
        number(float("nan"))
    assert number("1,25") == 1.25
    with pytest.raises(ValueError):
        aggregate([np.ones((2, 2))], [0])


def test_aggregation():
    a = matrix(2, [2])
    b = matrix(2, [8])
    g = aggregate([a, b], [1, 1])
    assert g[0, 1] == pytest.approx(4)
    assert np.allclose(g * g.T, 1)


def test_excel(workbook):
    data = read_excel(workbook, load_config())
    assert len(data["judgments"]) == 3 and len(data["judgments"][0]) == 51
    assert data["reconstructed"]
    book = load_workbook(workbook)
    book["Joao"]["B2"] = "=1+1"
    book.save(workbook)
    with pytest.raises(ValueError, match="Fórmula sem cache"):
        read_excel(workbook, load_config())


def test_missing_and_duplicate(workbook):
    book = load_workbook(workbook)
    book["Joao"].delete_rows(2)
    book.save(workbook)
    with pytest.raises(ValueError, match="ausente"):
        read_excel(workbook, load_config())
    create(workbook)
    book = load_workbook(workbook)
    book["Joao"].append(["Q01", 1, "duplicada"])
    book.save(workbook)
    with pytest.raises(ValueError, match="duplicada"):
        read_excel(workbook, load_config())


def test_pipeline_regression(workbook, tmp_path):
    output = tmp_path / "outputs"
    latex = tmp_path / "generated"
    result = run(
        workbook, output, ROOT / "config/study.yaml", latex=latex, allow_reconstructed=True
    )
    r = result["results"][-1]
    # Referência histórica apenas no teste, nunca na implementação.
    assert r["priorities"] == pytest.approx(
        [0.1813411433, 0.156086013, 0.336681516, 0.325891328], abs=1e-8
    )
    assert max(m["cr"] for x in result["results"] for m in x["matrices"]) == pytest.approx(
        0.022461862057
    )
    assert sum(len(x["matrices"]) for x in result["results"]) == 44
    assert sum(r["priorities"]) == pytest.approx(1)
    assert len(result["sensitivity"]["criteria"]) == 4
    for item in criteria_sensitivity(r, load_config()):
        for cross in item["crossings"]:
            assert 0 < cross["weight"] < 1
    assert (output / "tables/results.xlsx").exists()
    assert (latex / "results.tex").read_text().count("newcommand") > 50
    assert (latex / "figures/final_ranking.pdf").exists()
    assert not semantic_checks(
        result["results"], read_excel(workbook, load_config())["performance"], load_config()
    )
    assert result["warnings"]  # Reconstrução sempre bloqueia versão final.
    with pytest.raises(ValueError, match="reconstruída"):
        run(workbook, output, ROOT / "config/study.yaml")


def test_real_workbook():
    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Fonte primária não distribuída neste checkout")
    data = read_excel(path, load_config())
    assert len(data["judgment_records"]) == 153
    assert len(data["sources"]) == 28
    assert not data["reconstructed"]
    assert data["eligibility_limits"] == {"min_control": 80, "max_damage": 10}
    assert "64.849" not in str(data["farm"])
    assert any("hipóteses" in w for w in data["warnings"])


def test_crossings_analytical():
    from ahp_maize.priorities import synthesize

    config = load_config()
    ms = [matrix(4, [1] * 6)] + [matrix(2, [1])] * 3 + [matrix(4, [1] * 6)] * 7
    result = synthesize(ms, config["indicators"])
    for s in criteria_sensitivity(result, config):
        assert not s["crossings"]
        assert np.allclose(s["priorities"], 0.25)


def test_semantic_guard():
    from ahp_maize.priorities import synthesize

    config = load_config()
    ms = [matrix(4, [1] * 6)] + [matrix(2, [1])] * 3 + [matrix(4, [1] * 6)] * 7
    result = synthesize(ms, config["indicators"])
    assert semantic_checks([result] * 4, np.ones((7, 4)), config)


def test_recorded_not_overwritten(workbook):
    book = load_workbook(workbook)
    book["Joao"]["B11"] = 9
    book.save(workbook)
    data = read_excel(workbook, load_config())
    assert data["judgments"][0][9] == 9


def test_bad_unit(workbook):
    book = load_workbook(workbook)
    book["Dados"]["B2"] = "USD"
    book.save(workbook)
    with pytest.raises(ValueError, match="Unidade"):
        read_excel(workbook, load_config())


def test_article_original_preserved():
    import hashlib

    original = ROOT / "paper/original/artigo_original.tex"
    assert hashlib.sha256(original.read_bytes()).hexdigest() == (
        "17af511bbf63628661906fe19e3f33d5013f235e71013af080f799636b2f7dd7"
    )


def test_bibliography_and_dynamic_tables():
    import re

    text = (ROOT / "paper/main.tex").read_text()
    keys = set(re.findall(r"@article\{([^,]+)", (ROOT / "paper/references.bib").read_text()))
    cited = {k for group in re.findall(r"\\cite[pt]\{([^}]+)\}", text) for k in group.split(",")}
    assert keys == cited
    assert r"\input{generated/results.tex}" in text
    for name in [
        "performance",
        "subcriteria_weights",
        "consistency",
        "ranking",
        "leadership",
        "indicator_scenarios",
    ]:
        assert rf"\input{{generated/tables/{name}.tex}}" in text
    assert "33,67" not in text and "32,59" not in text


@pytest.mark.parametrize("area", [3, 6])
def test_article_explanatory_tables_follow_the_run(tmp_path, area):
    import copy
    import re

    from ahp_maize.analysis import evaluate
    from ahp_maize.latex_export import export_latex
    from ahp_maize.reporting import build_tables

    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Fonte primária não distribuída")
    config = load_config()
    data = read_excel(path, config)
    config.update(data["study"])
    data["collection_answers"]["area_milho"] = area
    original = copy.deepcopy(data)
    calculation = evaluate(data, config)
    tables = build_tables(data, calculation, config)
    export_latex(
        calculation["results"], data["performance"], calculation["sensitivity"], tables,
        config, tmp_path,
    )
    totals = (tmp_path / "tables/farm_totals.tex").read_text()
    robot_cost = f"{area * data['performance'][0, 3]:.2f}".replace(".", ",")
    assert f"Robô & {robot_cost}" in totals
    assert f"Manual & {area * 450:.2f}".replace(".", ",") in totals
    contribution_text = (tmp_path / "tables/contributions.tex").read_text()
    values = [
        [float(x.replace(",", ".")) for x in line.split(" & ")[1:]]
        for line in re.findall(r"^(.+?) \\\\\n", contribution_text, re.M)
    ]
    sums = np.array(values).sum(axis=0)
    group = calculation["results"][-1]["priorities"]
    assert sums == pytest.approx([group[2] * 100, group[3] * 100, (group[3] - group[2]) * 100], abs=1e-4)
    scenario_text = (tmp_path / "tables/indicator_scenarios.tex").read_text()
    assert "S31 & 47,5 & Não" in scenario_text
    assert "S31 & 95 & Sim" in scenario_text
    assert data["sources"] == original["sources"]
    assert data["judgments"] == original["judgments"]


def test_native_invalid_choice(tmp_path):
    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Fonte não distribuída")
    target = tmp_path / "invalid.xlsx"
    book = load_workbook(path)
    cached = load_workbook(path, data_only=True)
    for sheet in book:
        for row in sheet:
            for cell in row:
                if cell.data_type == "f":
                    cell.value = cached[sheet.title][cell.coordinate].value
    book["Joao"]["D12"] = "Não sei"
    book.save(target)
    with pytest.raises(ValueError, match="Escolha incompatível"):
        read_excel(target, load_config())


def test_settings_do_not_duplicate_study():
    from ahp_maize.config import read_yaml

    settings = read_yaml(ROOT / "config/study.yaml")
    assert set(settings) == {"consistency_limit", "sensitivity"}


def test_native_metadata_and_cost_follow_excel(tmp_path):
    from ahp_maize.sensitivity import robot_cost

    path = ROOT / "Coleta AHP.xlsm"
    if not path.exists():
        pytest.skip("Fonte não distribuída")
    book = load_workbook(path)
    cached = load_workbook(path, data_only=True)
    for sheet in book:
        for row in sheet:
            for cell in row:
                if cell.data_type == "f":
                    cell.value = cached[sheet.title][cell.coordinate].value
    book["Fazenda"]["B34"] = 85
    book["Dados"]["F29"] = (
        "Energia R$ 2,50 + trabalho R$ 180 + depreciação R$ 3 + manutenção R$ 1,00 por ha."
    )
    book["Joao"]["B2"] = "João teste. Avaliação individual"
    target = tmp_path / "changed.xlsx"
    book.save(target)
    data = read_excel(target, load_config())
    study = data["study"]
    assert study["participants"][0] == "João teste"
    assert study["eligibility"]["min_control"] == 85
    assert study["criteria"][0] == "Custos"
    assert study["alternatives"] == ["Manual", "Mecânica", "Química", "Robô"]
    assert robot_cost(study) == {
        "labor": 180.0,
        "electricity": 2.5,
        "depreciation": 3.0,
        "maintenance": 1.0,
    }
    assert study["indicators"][1]["benefit"]
    # Não reescrever o indicador de custo automaticamente a partir da nota.
    assert data["performance"][0, 3] == 153.93

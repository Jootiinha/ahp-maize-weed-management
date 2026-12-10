from pathlib import Path
import copy
import pytest
from openpyxl import load_workbook
from ahp_maize.scenarios import import_workbook, revise, decode, encode
from ahp_maize.questionnaire import question_rows, parse_questions

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def document():
    if not (ROOT / "Coleta AHP.xlsm").exists():
        pytest.skip("Fonte não distribuída")
    return import_workbook(ROOT / "Coleta AHP.xlsm")


@pytest.mark.parametrize("index,sheet", [(0, "Joao"), (1, "Henrique"), (2, "Luiz")])
def test_every_question_matches_excel(document, index, sheet):
    book = load_workbook(ROOT / "Coleta AHP.xlsm", data_only=True)
    original = {
        r[0].value: [c.value for c in r] for r in book[sheet] if str(r[0].value).startswith("Q")
    }
    rows = question_rows(document, index)
    assert len(rows) == 51
    assert [r["Questão"] for r in rows] == list(original)
    for row in rows:
        q, a, b, choice, force, reason = original[row["Questão"]]
        assert row["Opção A"] == a and row["Opção B"] == b
        assert row["Escolha"] == ("Igual" if choice == "Igual" else ("A" if choice == a else "B"))
        assert row["Intensidade"] == force and row["Justificativa"] == reason
    ratios, reasons = parse_questions(rows)
    assert ratios == document["data"]["judgments"][index]
    assert len(reasons) == 51
    book.close()


def test_q51_edit_and_justification_survive_json(document):
    rows = question_rows(document, 0)
    rows[-1].update(Escolha="A", Intensidade=5, Justificativa="Hipótese alterada pelo pesquisador")
    ratios, reasons = parse_questions(rows)
    judgments = copy.deepcopy(document["data"]["judgments"])
    judgments[0] = ratios
    child = revise(
        document,
        document["data"]["performance"],
        judgments,
        document["weights"],
        document["data"]["study"]["eligibility"],
        "recorded",
        "Respostas alteradas",
        "Teste de sensibilidade",
        question_reasons={"0": reasons},
    )
    restored = decode(encode(child))
    assert restored["data"]["judgments"][0][50] == 5
    displayed = question_rows(restored, 0, reasons=restored["question_reasons"]["0"])
    assert displayed[-1]["Justificativa"] == "Hipótese alterada pelo pesquisador"
    assert document["data"]["judgments"][0][50] != 5


def test_question_validation(document):
    rows = question_rows(document, 0)
    with pytest.raises(ValueError, match="Q01–Q51"):
        parse_questions(rows[:-1])
    rows[0]["Intensidade"] = 3
    with pytest.raises(ValueError, match="Igual"):
        parse_questions(rows)

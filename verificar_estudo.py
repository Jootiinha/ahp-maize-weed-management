"""Regressão da unidade física e consistência entre os resumos do artigo."""
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import N, PASSADAS_POR_LINHA, X, run

DADOS = Path(__file__).parent / "dados"
METODOS = ("discreto", "continuo", "hibrido")


def ler(nome):
    return pd.read_csv(DADOS / (nome + ".csv"))


def verificar_referencia():
    assert PASSADAS_POR_LINHA == 2
    np.testing.assert_allclose(X[3], [244.3041666667, 1 / 12, 12, 80, 3, 8.1, 0])
    ranking = ler("ranking")
    principal = ranking.query(
        "cenario == 'principal' and sem_trabalho and not sem_recursos"
    )
    assert principal.perfil.nunique() == 7
    for metodo in METODOS:
        ids, notas = run(X, "principal", metodo, filtering=True)
        assert ids.tolist() == [0, 1, 3]
        grupo = principal.query("perfil == 'Grupo' and metodo == @metodo")
        np.testing.assert_allclose(grupo.set_index("alternativa").loc[N[ids], "prioridade"], notas)
        assert N[ids[notas.argmax()]] == ("Robô" if metodo == "continuo" else "Mecânico")
        for coluna, valor in [(3, 79.99), (4, 10.01)]:
            dados = X.copy()
            dados[3, coluna] = valor
            ids, _ = run(dados, "principal", metodo, filtering=True)
            assert ids.tolist() == [0, 1]
        ids, notas = run(X, "principal", metodo, filtering=True, threshold=99)
        assert not len(ids) and not len(notas)
    partes = ler("contribuicoes")
    assert np.isclose(partes.diferenca_pp.sum(), 1.4233179883)
    vida = ler("utilizacao").set_index("ha")
    assert vida.loc[300, "anos_12ha"] == 25
    assert np.isclose(vida.loc[300, "custo"], X[3, 0])


def verificar_simulacoes():
    opcoes = ["Manual", "Mecânico", "Robô"]
    limites = ler("limiares").set_index(["controle", "dano"])
    base = limites.loc[(80, 10)]
    assert base["Robô"] == 33247 and base["so_manual"] == 27802
    assert limites.loc[(85, 10), "nenhuma"] == 6245
    assert limites[["nenhuma", "uma", "duas", "tres"]].sum(axis=1).eq(100000).all()
    elegiveis = ler("elegibilidade").set_index("alternativa").frequencia
    np.testing.assert_allclose(base[opcoes] / 100000, elegiveis[opcoes])
    cond = ler("lideranca_condicional")
    assert cond[opcoes + ["Nenhuma"]].sum(axis=1).eq(cond.n).all()
    rec = cond.query("regra == 'recalculado'").set_index(["metodo", "recorte"])
    for metodo in METODOS:
        bloco = rec.loc[metodo]
        for chave in ["uma", "duas", "tres"]:
            assert bloco.loc[chave, "n"] == base[chave]
        assert bloco.loc["robo_elegivel", "n"] == base["Robô"]
        assert bloco.loc["tres", opcoes].idxmax() == "Mecânico"
        assert bloco.loc["duas_ou_mais", opcoes].idxmax() == "Manual"
        assert bloco.loc["total", "trocas"] == bloco.loc["duas", "trocas"]
    for arquivo, filtro, n, tabela in [
        ("frequencias", True, 100000, rec.xs("total", level="recorte")),
        ("frequencias_10000", False, 10000,
         ler("fontes_variacao").query("bloco == 'ambos'").set_index("metodo")),
    ]:
        freq = ler(arquivo).query("cenario == 'principal' and filtro80_10 == @filtro")
        matriz = freq.pivot(index="metodo", columns="lider", values="frequencia")
        np.testing.assert_allclose(matriz[opcoes], tabela.loc[matriz.index, opcoes] / n)
    assert np.isclose(ler("comparacao_10k_100k").diferenca_pp.max(), 0.776)


if __name__ == "__main__":
    verificar_referencia()
    verificar_simulacoes()
    print("Unidade física, classificação, filtros e resumos conferidos.")

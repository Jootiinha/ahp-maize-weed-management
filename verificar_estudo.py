"""Regressão da unidade física e consistência entre os resumos do artigo."""
from pathlib import Path

import numpy as np
import pandas as pd

from comparar_campo import comparar, resumir_campo
from modelo import (AUTONOMIA_H, HA_ANO, J, KWH_NOMINAIS, MANUTENCAO_SAFRA, N,
                    PASSADAS_POR_LINHA, VIDA_HA, X, operacao_robo, run)

DADOS = Path(__file__).parent / "dados"
METODOS = ("discreto", "continuo", "hibrido")


def ler(nome):
    return pd.read_csv(DADOS / (nome + ".csv"))


def verificar_campo():
    campo = ler("observacoes_campo")
    resumo = comparar(campo)
    pd.testing.assert_frame_equal(resumo, ler("campo_c3").set_index("manejo"))
    assert campo.linha_fonte.tolist() == list(range(10, 18))
    assert campo.groupby("manejo").local.nunique().eq(1).all() and campo.local.nunique() == 3
    np.testing.assert_array_equal(
        resumo.loc[["Manual", "Mecânico", "Robô"]].iloc[:, :4],
        [[2, 2, 0, 0], [2, 1, 0, 0], [4, 2, 3, 1]],
    )
    # Contraste descritivo ao retirar, sucessivamente, uma linha da ficha.
    sem_evento = [linha for linha in campo.linha_fonte
                  if resumir_campo(campo[campo.linha_fonte != linha]).pouco_e_sem_dano.sum() == 0]
    assert sem_evento == [16] and campo.loc[campo.linha_fonte == 16, "mes"].item() == "Outubro"
    c3 = resumo.filter(like="c3_")
    np.testing.assert_allclose(c3.sum(), 100)
    assert c3.idxmax().tolist() == ["Manual", "Robô", "Manual"]
    # Conferência independente de M2 por normalização direta dos indicadores.
    opcoes = X[[0, 1, 3]]
    controle, dano = opcoes[:, 3], 1 / opcoes[:, 4]
    razao = np.prod(J[:, 7]) ** (1 / len(J))
    local = (razao * controle / controle.sum() + dano / dano.sum()) / (1 + razao)
    np.testing.assert_allclose(c3.loc[N[[0, 1, 3]], "c3_continuo_pct"], 100 * local)
    np.testing.assert_allclose(J[:, 7] / (1 + J[:, 7]), [0.75, 0.75, 0.25])


def verificar_referencia():
    assert PASSADAS_POR_LINHA == 2
    assert HA_ANO == 12 and VIDA_HA == 24 and MANUTENCAO_SAFRA == 100
    assert AUTONOMIA_H == 8 and np.isclose(KWH_NOMINAIS, 0.108)
    np.testing.assert_allclose(X[3], [450.192375, 1 / 12, 12, 80, 3, 0.729, 0])
    assert np.isclose(operacao_robo(manutencao_safra=0)[0], X[3, 0] - 100 / 6)
    assert np.isclose(operacao_robo(horas=8)[3] / 3.6, 0.135)
    distancia = 10000 / 0.50 * PASSADAS_POR_LINHA
    assert distancia == 40000 and np.isclose(50 * 3600 * X[3, 2] / distancia, 54)
    assert np.isclose(KWH_NOMINAIS * 1000 / AUTONOMIA_H, 13.5)
    assert np.isclose(X[3, 0] * VIDA_HA, 5000 + 4 * 100 + 288 * 18.75 + 4.617)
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
        assert N[ids[notas.argmax()]] == "Mecânico"
        for i, nome in enumerate(("João", "Henrique", "Luiz")):
            for perfil, juizes in [(nome, J[[i]]), ("Sem " + nome, np.delete(J, i, axis=0))]:
                linhas = principal.query("perfil == @perfil and metodo == @metodo")
                esperado = run(X, "principal", metodo, juizes)[1]
                np.testing.assert_allclose(
                    linhas.set_index("alternativa").loc[N[ids], "prioridade"], esperado
                )
        for coluna, valor in [(3, 79.99), (4, 10.01)]:
            dados = X.copy()
            dados[3, coluna] = valor
            ids, _ = run(dados, "principal", metodo, filtering=True)
            assert ids.tolist() == [0, 1]
        ids, notas = run(X, "principal", metodo, filtering=True, threshold=99)
        assert not len(ids) and not len(notas)
    partes = ler("contribuicoes")
    assert np.isclose(partes.diferenca_pp.sum(), -1.9271075691)
    vida = ler("utilizacao").set_index("ha")
    assert vida.loc[24, "anos"] == 2
    assert np.isclose(vida.loc[24, "custo"], X[3, 0])
    assert vida.loc[18, "economia"] < vida.loc[24, "economia"] < 0 < vida.loc[30, "economia"]
    pontos = ler("limiares_operacionais").set_index("variavel")
    np.testing.assert_allclose(pontos.loc[["operacao", "supervisao"], "h_ha"],
                               [9.619221192, 5.316566652])
    np.testing.assert_allclose(pontos["Robô"], pontos["Mecânico"])
    assert (pontos["Manual"] < pontos["Robô"]).all()
    casos = ler("variacao_local")
    dano = casos.query("metodo == 'continuo' and indicador == 'Dano'")
    limiar = dano.loc[np.isclose(dano["Robô"], dano["Mecânico"]), "valor"].item()
    assert np.isclose(limiar, 2.247283795)
    centavos = casos.query("alternativa == 'Robô' and indicador == 'Custo' and metodo == 'hibrido'")
    assert centavos["Robô"].max() - centavos["Robô"].min() > 0.13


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
    lideres = ler("lideranca_limites").set_index(["controle", "dano", "metodo"])
    assert len(lideres) == len(limites) * len(METODOS) and lideres.index.is_unique
    assert lideres.sum(axis=1).eq(100000).all()
    assert (lideres[opcoes].idxmax(axis=1) == "Manual").all()
    freq = ler("frequencias").query("cenario == 'principal' and not filtro80_10")
    m1 = freq.query("metodo == 'discreto'").set_index("lider").frequencia
    dif = m1["Mecânico"] - m1["Manual"]
    erro = np.sqrt((m1["Mecânico"] + m1["Manual"] - dif**2) / 99999)
    assert np.isclose(dif * 100, 0.09) and np.isclose(erro * 100, 0.31546936)
    for metodo in METODOS:
        bloco = rec.loc[metodo]
        casos = lideres.xs(metodo, level="metodo").loc[limites.index]
        np.testing.assert_array_equal(casos.Nenhuma, limites.nenhuma)
        assert (casos[opcoes] <= limites[opcoes]).all().all()
        assert (casos["Manual"] >= limites.so_manual).all()
        np.testing.assert_array_equal(casos.loc[(80, 10), opcoes], bloco.loc["total", opcoes])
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
    assert np.isclose(ler("comparacao_10k_100k").diferenca_pp.max(), 0.756)


def verificar_robustez():
    opcoes = ["Manual", "Mecânico", "Robô"]
    cortes = ler("cortes").set_index(["metodo", "controle_minimo"])
    assert len(cortes) == 9 and cortes.index.is_unique
    for metodo in METODOS:
        for corte in (80, 80.01, 85):
            linha = cortes.loc[(metodo, corte)]
            ids, notas = run(X, "principal", metodo, filtering=True, threshold=corte)
            esperado = np.full(len(N), np.nan)
            esperado[ids] = notas
            np.testing.assert_allclose(linha[opcoes].to_numpy(float), esperado[[0, 1, 3]])
            assert linha.lider == ("Mecânico" if corte == 80 else "Manual")
        np.testing.assert_allclose(cortes.loc[(metodo, 80.01), opcoes].to_numpy(float),
                                   cortes.loc[(metodo, 85), opcoes].to_numpy(float))

    trans = ler("transicoes_m2")
    assert trans.n.sum() == 100000
    trocas = trans[trans.antes != trans.depois]
    assert trocas.depois.eq("Manual").all()
    assert trocas.groupby("antes").n.sum().to_dict() == {"Mecânico": 16483, "Robô": 1778}
    cond = ler("lideranca_condicional").query("metodo == 'continuo' and recorte == 'total'")
    for coluna, regra in [("antes", "preservado"), ("depois", "recalculado")]:
        totais = trans.groupby(coluna).n.sum()
        linha = cond.set_index("regra").loc[regra]
        np.testing.assert_array_equal(totais[opcoes], linha[opcoes])
        assert linha.trocas == trocas.n.sum()

    margens = ler("margens_m2").set_index(["elegiveis", "regra"])
    np.testing.assert_allclose(margens.iloc[:, :-1].sum(axis=1), margens.total_pp)
    assert margens.loc[("A1+A2", "preservado"), "total_pp"] < 0
    assert margens.loc[("A1+A2", "recalculado"), "total_pp"] > 0
    sem = ler("sem_c4").set_index("metodo").loc[list(METODOS), opcoes]
    assert sem.sum(axis=1).eq(100000).all()
    assert sem.idxmax(axis=1).tolist() == ["Manual", "Mecânico", "Manual"]
    variacoes = ler("sensibilidade_m2").set_index(["k_MJ_ha", "escala_controle_dano"])
    assert variacoes.sum(axis=1).eq(100000).all()
    assert variacoes.idxmax(axis=1).eq("Manual").all()
    np.testing.assert_array_equal(variacoes.loc[(36, 1), opcoes], totais[opcoes])
    assert variacoes.loc[(36, 0.5), "Manual"] - variacoes.loc[(36, 1), "Manual"] == 10122


if __name__ == "__main__":
    verificar_campo()
    verificar_referencia()
    verificar_simulacoes()
    verificar_robustez()
    print("Ficha, C3, unidade física, classificação, filtros, resumos e robustez conferidos.")

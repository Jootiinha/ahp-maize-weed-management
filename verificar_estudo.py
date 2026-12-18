"""Regressão da unidade física e consistência entre os resumos do artigo."""
import json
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


def verificar_limites_energia():
    """Empates entre manual e trator em M2 com pesos e desempenhos fixos."""
    for corte, publicado in [(80, 0.865), (85, 844.305)]:
        def margem(k):
            ids, p = run(X, "principal", "continuo", filtering=True, threshold=corte, k=k)
            assert ids.tolist() == ([0, 1, 3] if corte == 80 else [0, 1])
            assert len(ids) == 2 or p[2] < p[0]
            return p[0] - p[1]

        inferior, superior = 0.001, 1000.0
        assert margem(inferior) > 0 > margem(superior)
        while superior - inferior > 1e-9:
            meio = (inferior + superior) / 2
            if margem(meio) > 0:
                inferior = meio
            else:
                superior = meio
        k = (inferior + superior) / 2
        assert round(k, 3) == publicado and abs(margem(k)) < 1e-10
        assert margem(k - 0.001) > 0 > margem(k + 0.001)
        print(f"M2 distributiva, filtro {corte}/10: empate em k = {k:.6f} MJ/ha.")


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


def verificar_cortes_pareados():
    pares = ler("inversoes")
    assert (pares.n > 0).all() and not pares.iloc[:, :-1].duplicated().any()
    assert (pares.robo_ultimo_80 + pares.robo_primeiro_80 <= 1).all()
    for quadro, totais, ida, volta in [
        (pares, [10843]*3, [855, 4603, 1924], [266, 0, 1108]),
        (pares[pares.robo_ultimo_80 == 1], [10420, 8146, 10001],
         [853, 3435, 1823], [266, 0, 1107]),
    ]:
        for i, regra in enumerate(("M1", "M2", "M3")):
            r = quadro[quadro.metodo == regra]
            sentido = r.melhor_do_par_80 - r.melhor_do_par_85
            assert r.n.sum() == totais[i]
            assert r.loc[sentido == 1, "n"].sum() == ida[i]
            assert r.loc[sentido == -1, "n"].sum() == volta[i]
    m2 = pares[(pares.metodo == "M2") & (pares.melhor_do_par_80 != pares.melhor_do_par_85)]
    assert m2.groupby("robo_primeiro_80").n.sum().to_dict() == {0: 4127, 1: 476}
    fixas = ler("margens_fixas").set_index("corte")
    np.testing.assert_allclose(fixas.iloc[:, :-1].sum(axis=1), fixas.total_pp)
    empates = ler("empates")
    assert len(empates) == 9 and (empates.margem80 < 0).all()
    assert ((empates.margem85 > 0) == ((empates.regra == "M2") |
                                      (empates.teste == "referencia"))).all()
    for corte in (80, 85):
        manual, mecanico, margem = [empates[col + str(corte)]
                                    for col in ("manual", "mecanico", "margem")]
        np.testing.assert_allclose(manual - mecanico, margem)
        ref = (empates.regra == "M2") & (empates.teste == "referencia")
        np.testing.assert_allclose(margem[ref].item(), fixas.loc[corte, "total_pp"])
    margens = ler("margens").set_index(["conjunto", "notas"])
    np.testing.assert_allclose(margens.iloc[:, 1:-1].sum(axis=1), margens.total)
    for nome, quantidade in [("par", 38951), ("troca", 16483)]:
        assert margens.loc[nome].n.eq(quantidade).all()
    np.testing.assert_allclose(margens.loc["troca"].total, [-1.968389, 2.492229], atol=1e-6)
    energia = ler("energia").set_index("variante")
    assert energia.sum(axis=1).eq(100000).all()
    np.testing.assert_array_equal(energia.loc["sem_C4_proporcional"], [44627, 53227, 2146])
    np.testing.assert_array_equal(energia.loc["sem_C4_submatriz"],
                                  ler("sem_c4").set_index("metodo").loc["continuo"])


def verificar_sintese_ahp():
    cols = ["Manual", "Mecânico", "Robô"]
    pesos = ler("ahp_pesos").set_index("perfil")
    for perfil, j in (("Grupo", J), ("João", J[[0]]), ("Luiz", J[[2]]), ("Henrique", J[[1]])):
        contribuicoes = {}
        run(X, "principal", "continuo", j, contributions=contribuicoes)
        linha = pesos.loc[perfil]
        np.testing.assert_allclose(
            [v.sum() for v in contribuicoes.values()],
            linha[["C1", "C2", "controle_global", "dano_global", "C4"]].to_numpy(float))
        np.testing.assert_allclose(linha.C3, linha.controle_global + linha.dano_global)
    fixos = ler("ahp_fixos").set_index(["regra", "corte", "variante"])
    np.testing.assert_allclose(fixos[cols].sum(axis=1), 1)
    for corte in (80, 85):
        for regra in (1, 2, 3):
            for variante in ("AIJ", "AIP_aritmetica"):
                assert fixos.loc[(regra, corte, variante), "lider"] == (
                    "Mecânico" if corte == 80 else "Manual")
        assert fixos.loc[(2, corte, "ideal_relativo"), "lider"] == "Manual"

    resumo = ler("ahp_sintese").set_index("variante").loc[
        ["AIJ_distributivo", "AIJ_ideal_relativo", "AIP_distributivo"]]
    assert resumo[cols].sum(axis=1).eq(100000).all()
    assert resumo.trocas_vs_base80.tolist() == [0, 9332, 3190]
    assert resumo.A2_A1.tolist() == [4603, 1020, 4168]
    assert resumo.A1_A2.tolist() == [0, 11, 0]
    assert (resumo.inversoes == resumo.A2_A1 + resumo.A1_A2).all()
    np.testing.assert_allclose(resumo.pct_inversoes, 100 * resumo.inversoes / 10843)
    trab = ler("ahp_trabalho")
    np.testing.assert_allclose(trab[cols].sum(axis=1), 1)
    assert trab[cols].idxmax(axis=1).tolist() == ["Robô", "Robô", "Mecânico"]
    assert ler("ahp_consistencia_simulada").acima_010.eq(0).all()

    painel = json.loads((DADOS / "ahp_painel.json").read_text())
    html = (DADOS.parent / "painel-AHP.html").read_text()
    assert json.loads(html.split("const dados=")[1].split(";")[0]) == painel
    limites = ler("ahp_limites_Q08").query("regra == 2")
    for corte, par in [(80, (1, 2)), (85, (0, 1))]:
        for modo, variante in [("maximo", "ideal_relativo"), ("soma", "AIJ")]:
            base, taxa = np.asarray(painel[modo + str(corte)])
            pontos = base + taxa * painel["q"]
            alvo = fixos.loc[(2, corte, variante), cols].fillna(0).to_numpy(float)
            np.testing.assert_allclose(pontos / pontos.sum(), alvo)
        t = limites[limites.corte == corte]
        assert t.controle_de.min() == 0.1 and t.controle_ate.max() == 0.9
        q = t.controle_ate.min()
        assert q == t.controle_de.max()
        p = base + taxa * q
        np.testing.assert_allclose(p[list(par)], p.max(), rtol=0, atol=1e-12)


def verificar_pareamento_ahp():
    n = 10843
    regras = ler("pares_cruzamento").set_index("regra")
    assert regras.n.eq(n).all()
    assert (regras.A2_A1 + regras.A1_A2).equals(regras.total)
    np.testing.assert_allclose(regras.pct, 100 * regras.total / n)
    ordem = ["AIJ_D", "AIJ_I", "AIP_D", "AIP_I", "AIP_I_bruto"]
    np.testing.assert_array_equal(regras.loc[ordem, ["A2_A1", "A1_A2"]],
                                  [[4603, 0], [1020, 11], [4168, 0], [1198, 2], [1016, 14]])
    direcoes = ler("pares_sentidos")
    assert direcoes.n.sum() == n
    assert direcoes.query("AIJ_D == 'A2_A1' and AIJ_I == 'A2_A1'").n.sum() == 1019
    pares = ler("pares_pareamento").set_index(["distributiva_inverte", "ideal_inverte"]).n
    d = direcoes.AIJ_D.ne("estavel").rename("distributiva_inverte")
    i = direcoes.AIJ_I.ne("estavel").rename("ideal_inverte")
    pd.testing.assert_series_equal(direcoes.n.groupby([d, i]).sum(), pares.sort_index())
    x = np.repeat(d.astype(int) - i.astype(int), direcoes.n).to_numpy()
    contraste = ler("pares_contrastes").iloc[0]
    assert contraste.n == n
    delta = 100 * x.mean()
    np.testing.assert_allclose(contraste.diferenca_pp, delta)
    np.testing.assert_allclose(contraste.erro_padrao_pp, 100 * x.std(ddof=1) / np.sqrt(n))
    np.testing.assert_allclose(contraste.interacao_pp,
                               delta - regras.loc["AIP_D", "pct"] + regras.loc["AIP_I", "pct"])

    maximos = ler("pares_maximos").set_index("maximo_perdido")
    assert maximos.sum().tolist() == [n, 4603, 1020, 11]
    assert maximos.loc["nenhum"].tolist() == [3835, 1418, 0, 0]
    assert maximos.loc["custo", "ideal_A1_A2"] == 11
    isolados = ler("pares_isolamento").set_index("sentido")
    np.testing.assert_array_equal(isolados.loc[["A2_A1", "A1_A2"]],
                                  [[1020, 7, 989, 8, 16], [11, 11, 0, 0, 0]])
    tol = ler("pares_margem_minima")
    np.testing.assert_allclose(tol.pct_total, 100 * tol.inversoes / n)
    for nome, valores in [("AIJ_D", [4603, 4432, 3597, 2570]), ("AIJ_I", [1031, 857, 426, 139])]:
        serie = tol[tol.sintese == nome].sort_values("eps_pp")
        assert serie.eps_pp.tolist() == [0, 0.1, 0.5, 1]
        assert serie.inversoes.tolist() == valores

    coef = ler("pares_coeficientes")
    np.testing.assert_allclose(coef[["g", "equivalente_80", "equivalente_85"]].sum(), 1)
    fixos = ler("ahp_fixos").query("regra == 2").set_index(["variante", "corte"])
    for corte in (80, 85):
        for modo, nome in [("D", "AIJ"), ("I", "ideal_relativo")]:
            ref = fixos.loc[(nome, corte)]
            margem = coef[f"{modo}{corte}_margem_pp"].sum()
            np.testing.assert_allclose(margem, 100 * (ref.Manual - ref["Mecânico"]), atol=1e-12, rtol=0)


def verificar_contrastes_m2():
    # Confrontar as contagens por evento com as transições de liderança.
    transicoes = ler("m2_liderancas")
    eventos = ler("m2_eventos").set_index(["modo", "evento"])
    sens = ler("m2_sensibilidade").set_index("teste")
    fixos = ler("m2_fixos").set_index(["teste", "modo"])
    assert sens.loc["remocao_hipotetica_80", "n"] == 19423
    assert sens.drop("remocao_hipotetica_80").n.eq(10843).all()
    np.testing.assert_allclose(sens.contraste_pp, sens.D_pct - sens.I_pct)
    np.testing.assert_allclose(fixos[["manual80", "trator80", "robo80"]].sum(axis=1), 100)
    np.testing.assert_allclose(fixos[["manual85", "trator85"]].sum(axis=1), 100)
    for modo, total, inv in [("D", 4866, 4603), ("I", 1780, 1031)]:
        recorte = transicoes[transicoes.modo == modo]
        freq = eventos.loc[modo]
        assert recorte.n.sum() == 10843
        assert recorte.inversoes.sum() == freq.loc["inversao_par", "n"] == inv
        assert recorte.loc[recorte.antes != recorte.depois, "n"].sum() == total
        assert freq.loc["troca_lider_total", "n"] == total
        excluidos = recorte.loc[recorte.antes == "robo", "n"].sum()
        assert excluidos == freq.loc["lider_excluido", "n"]
        assert total - excluidos == freq.loc["troca_entre_remanescentes", "n"]
        np.testing.assert_allclose(freq.pct, 100 * freq.n / 10843)
        np.testing.assert_allclose(sens[modo + "_pct"], 100 * sens[modo + "_n"] / sens.n)
        assert sens.loc["referencia", modo + "_n"] == inv
        assert fixos.loc[("Q07", modo), "lider80"] == "robo"
        for teste, coluna in [("referencia", 0), ("Q07", 1), ("proporcional", 2)]:
            esperado = ([4603, 3727, 2862] if modo == "D" else [1031, 984, 561])[coluna]
            assert sens.loc[teste, modo + "_n"] == esperado
    np.testing.assert_allclose(ler("m2_limiares_dano").beta,
                               [1.375, .720, 1.318], atol=.0005, rtol=0)
    geo = ler("m2_geometrica").set_index("corte")
    np.testing.assert_allclose(geo.sum(axis=1), 1)
    np.testing.assert_allclose(geo.loc[80, "manual"] / geo.loc[80, "trator"],
                               geo.loc[85, "manual"] / geo.loc[85, "trator"])


if __name__ == "__main__":
    verificar_campo()
    verificar_referencia()
    verificar_simulacoes()
    verificar_limites_energia()
    verificar_robustez()
    verificar_cortes_pareados()
    verificar_sintese_ahp()
    verificar_pareamento_ahp()
    verificar_contrastes_m2()
    print("Ficha, C3, unidade física, filtros, robustez, síntese AHP, pareamento, contrastes de M2 e painel conferidos.")

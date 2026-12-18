"""Diagnósticos adicionais do cenário principal. Execute após modelo.py."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import HA_ANO, HORAS_LIMPEZA, J, K, N, X, amostrar, operacao_robo, run

METODOS = ("discreto", "continuo", "hibrido")
LIMITES = [(75, 10), (80, 10), (85, 10), (80, 8), (80, 12)]


def limiares_operacionais(destino):
    """M2 com duas passadas, controle e dano fixos. Varia uma duração por vez."""
    linhas = []
    for indicador, lo in (("operacao", 8.), ("supervisao", 0.)):
        def avaliar(h):
            x = X.copy()
            if indicador == "operacao":
                x[3, [0, 1, 2, 5]] = operacao_robo(horas=h)
            else:
                x[3, 2] = h
                x[3, 0] -= (HORAS_LIMPEZA - h) * 18.75
            return x[3, 0], run(x, "principal", "continuo")[1]

        hi = HORAS_LIMPEZA
        assert avaliar(lo)[1].argmax() == 2 and avaliar(hi)[1].argmax() == 1
        for _ in range(45):
            h = (lo + hi) / 2
            custo, notas = avaliar(h)
            if notas[2] > notas[1]:
                lo = h
            else:
                hi = h
        assert np.isclose(notas[1], notas[2]) and notas[1] > notas[0]
        linhas.append((indicador, h, custo, *notas))
    pd.DataFrame(linhas, columns=["variavel", "h_ha", "custo", *N[[0, 1, 3]]]).to_csv(
        destino / "limiares_operacionais.csv", index=False)


def deterministico(destino):
    limiares_operacionais(destino)
    parcelas = {}
    ids, v = run(X, "principal", "continuo", contributions=parcelas)
    assert np.allclose(sum(parcelas.values()), v)
    tabela = pd.DataFrame(parcelas, index=N[ids]).T
    tabela["diferenca_pp"] = 100 * (tabela["Robô"] - tabela["Mecânico"])
    tabela.to_csv(destino / "contribuicoes.csv", index_label="indicador")

    def dano_robo(dano):
        x = X.copy()
        x[3, 4] = dano
        return run(x, "principal", "continuo")[1]

    lo, hi = 1., 4.
    assert dano_robo(lo).argmax() == 2 and dano_robo(hi).argmax() == 1
    for _ in range(45):
        meio = (lo + hi) / 2
        notas = dano_robo(meio)
        if notas[2] > notas[1]:
            lo = meio
        else:
            hi = meio
    print("Empate robô/mecânico em M2, dano (%):", meio)
    casos = []
    for i, h, valores in [(0, 0, [450, 449.99]), (3, 0, [449.99, 450, 450.01]), (3, 4, [2, 2.5, 3, 3.5, meio, 4]),
                          (3, 3, [80, 85, 89.9, 90])]:
        for valor in valores:
            x = X.copy()
            x[i, h] = valor
            for metodo in METODOS:
                ids, v = run(x, "principal", metodo)
                casos.append((metodo, N[i], K[h], valor, *v))
            if h == 0 and i == 0:
                # Teste de proximidade dos custos em relação ao mecânico.
                ajustado = x.copy()
                proximos = np.abs(x[:, 0] - x[1, 0]) <= 0.01 * x[1, 0]
                ajustado[proximos, 0] = x[1, 0]
                ids, v = run(ajustado, "principal", "discreto")
                casos.append(("discreto_faixa_1pct", N[i], K[h], valor, *v))
            if h == 3:
                # Substitui apenas a contribuição de controle em M3.
                parcelas = {}
                ids, v = run(x, "principal", "hibrido", contributions=parcelas)
                original = parcelas[K[h]]
                utilidade = 0.1 + 0.9 * (x[ids, h] - 60) / (98 - 60)
                notas = v - original + original.sum() * utilidade / utilidade.sum()
                assert np.isclose(notas.sum(), 1)
                casos.append(("hibrido_60_98", N[i], K[h], valor, *notas))
    pd.DataFrame(casos, columns=["metodo", "alternativa", "indicador", "valor",
                                *N[ids]]).to_csv(destino / "variacao_local.csv", index=False)
    custos = []
    for anos in (1, 1.5, 2, 2.5, 3, 4, 5, 6):
        vida = HA_ANO * anos
        custo = operacao_robo(vida=vida)[0]
        custos.append((vida, anos, custo, 450 - custo, (450 - custo) / 36))
    pd.DataFrame(custos, columns=["ha", "anos", "custo", "economia", "equilibrio_pct"]
                 ).to_csv(destino / "utilizacao.csv", index=False)


def simulacao(destino, seed):
    rng = np.random.default_rng(seed)
    controle = np.empty((100000, 3))
    dano = np.empty_like(controle)
    contagens = {(bloco, m): np.zeros(3, dtype=int)
                 for bloco in ("preferencias", "desempenhos", "ambos") for m in METODOS}
    # Índices 0, 1 e 3 de N, mais uma posição para nenhuma opção.
    vitorias = {(c, d, m): np.zeros(5, dtype=int)
                for c, d in LIMITES for m in METODOS}
    for i in range(len(controle)):
        x, j = amostrar(rng)
        controle[i] = x[[0, 1, 3], 3]
        dano[i] = x[[0, 1, 3], 4]
        # Dentro do mesmo sorteio, filtros com o mesmo conjunto elegível
        # produzem os mesmos escores. Reutiliza apenas esse resultado.
        lideres = {}
        for c, d in LIMITES:
            elegiveis = tuple(np.flatnonzero((controle[i] >= c) & (dano[i] <= d)))
            for m in METODOS:
                chave = (elegiveis, m)
                if chave not in lideres:
                    if len(elegiveis) <= 1:
                        lideres[chave] = (0, 1, 3)[elegiveis[0]] if elegiveis else 4
                    else:
                        opcoes, notas = run(x, "principal", m, j, filtering=True,
                                            threshold=c, damage=d)
                        lideres[chave] = opcoes[notas.argmax()]
                vitorias[c, d, m][lideres[chave]] += 1
        if i < 10000:
            for (bloco, m), totais in contagens.items():
                ids, v = run(X if bloco == "preferencias" else x, "principal", m,
                             J if bloco == "desempenhos" else j)
                totais[v.argmax()] += 1
    pd.DataFrame([(*chave, *totais) for chave, totais in contagens.items()],
                 columns=["bloco", "metodo", *N[ids]]).to_csv(
                     destino / "fontes_variacao.csv", index=False)
    pd.DataFrame([(*chave, *totais[[0, 1, 3, 4]]) for chave, totais in vitorias.items()],
                 columns=["controle", "dano", "metodo", *N[[0, 1, 3]], "Nenhuma"]).to_csv(
                     destino / "lideranca_limites.csv", index=False)
    linhas = []
    for c, d in LIMITES:
        mask = (controle >= c) & (dano <= d)
        n = mask.sum(axis=1)
        linhas.append((c, d, *mask.sum(axis=0), (mask[:, 0] & (n == 1)).sum(),
                       *np.bincount(n, minlength=4)))
    pd.DataFrame(linhas, columns=["controle", "dano", *N[ids], "so_manual",
                                  "nenhuma", "uma", "duas", "tres"]).to_csv(
                                      destino / "limiares.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", type=Path, default=Path(__file__).parent / "dados")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    deterministico(args.saida)
    simulacao(args.saida, args.seed)

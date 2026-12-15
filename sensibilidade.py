"""Diagnósticos adicionais do cenário principal. Execute após modelo.py."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import J, K, N, X, amostrar, operacao_robo, run

METODOS = ("discreto", "continuo", "hibrido")
LIMITES = [(75, 10), (80, 10), (85, 10), (80, 8), (80, 12)]


def deterministico(destino):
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

    lo, hi = 3., 4.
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
    for i, h, valores in [(0, 0, [450, 449.99]), (3, 4, [3, 3.5, meio, 4]),
                          (3, 3, [80, 85, 89.9, 90])]:
        for valor in valores:
            x = X.copy()
            x[i, h] = valor
            for metodo in METODOS:
                ids, v = run(x, "principal", metodo)
                casos.append((metodo, N[i], K[h], valor, *v))
            if h == 0:
                # Apenas a comparação entre os dois custos convencionais é afetada.
                ajustado = x.copy()
                if abs(valor - x[1, 0]) <= 0.01 * x[1, 0]:
                    ajustado[0, 0] = x[1, 0]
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
    for vida in (30, 60, 100, 120, 300, 500):
        custo = operacao_robo(vida=vida)[0]
        custos.append((vida, vida / (6 * 2), custo, 450 - custo, (450 - custo) / 36))
    pd.DataFrame(custos, columns=["ha", "anos_12ha", "custo", "economia", "equilibrio_pct"]
                 ).to_csv(destino / "utilizacao.csv", index=False)


def simulacao(destino, seed):
    rng = np.random.default_rng(seed)
    controle = np.empty((100000, 3))
    dano = np.empty_like(controle)
    contagens = {(bloco, m): np.zeros(3, dtype=int)
                 for bloco in ("preferencias", "desempenhos", "ambos") for m in METODOS}
    for i in range(len(controle)):
        x, j = amostrar(rng)
        controle[i] = x[[0, 1, 3], 3]
        dano[i] = x[[0, 1, 3], 4]
        if i < 10000:
            for (bloco, m), totais in contagens.items():
                ids, v = run(X if bloco == "preferencias" else x, "principal", m,
                             J if bloco == "desempenhos" else j)
                totais[v.argmax()] += 1
    pd.DataFrame([(*chave, *totais) for chave, totais in contagens.items()],
                 columns=["bloco", "metodo", *N[ids]]).to_csv(
                     destino / "fontes_variacao.csv", index=False)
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

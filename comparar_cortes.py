"""Comparações pareadas após o filtro de elegibilidade no cenário principal."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import X, amostrar, run
from robustez import IT, contar, elegibilidade, parcelas, pesos_m2
from sensibilidade import METODOS

REGRAS = dict(zip(("M1", "M2", "M3"), METODOS))


def casos_fixos(destino):
    linhas = []
    for teste, coluna, valor in [("referencia", 0, 450),
                                  ("custo_maior_manual", 0, 450.01),
                                  ("controle_menor_manual", 3, 89.9)]:
        x = X.copy()
        x[0, coluna] = valor
        for nome, metodo in REGRAS.items():
            linha = [teste, nome]
            for corte in (80, 85):
                ids, p = run(x, "principal", metodo, filtering=True, threshold=corte)
                assert list(ids) == ([0, 1, 3] if corte == 80 else [0, 1])
                linha.extend([p[0]*100, p[1]*100, (p[0]-p[1])*100])
            linhas.append(linha)
    pd.DataFrame(linhas, columns=["teste", "regra", "manual80", "mecanico80", "margem80",
                                  "manual85", "mecanico85", "margem85"]).to_csv(
        destino / "empates.csv", index=False)
    linhas = []
    for corte in (80, 85):
        contribuicoes = {}
        _, p = run(X, "principal", "continuo", filtering=True, threshold=corte,
                   contributions=contribuicoes)
        dif = [100*(v[0]-v[1]) for v in contribuicoes.values()]
        np.testing.assert_allclose(sum(dif), 100*(p[0]-p[1]))
        linhas.append([corte, *dif, sum(dif)])
    pd.DataFrame(linhas, columns=["corte", *contribuicoes, "total_pp"]).to_csv(
        destino / "margens_fixas.csv", index=False)


def comparar_cortes(destino, x, j, a, pesos, referencia):
    b = a & (x[:, [0, 1, 3], 3] >= 85)
    recorte = a.all(1) & b[:, 0] & b[:, 1] & ~b[:, 2]
    assert a.all(1).sum() == 19423 and recorte.sum() == 10843
    direto = parcelas(x[recorte], b[recorte], pesos[recorte]).sum(2)
    linhas = []
    for nome, metodo in REGRAS.items():
        contagem = Counter()
        for k, i in enumerate(np.flatnonzero(recorte)):
            ids, p = run(x[i], "principal", metodo, j[i], filtering=True, threshold=80)
            ids2, q = run(x[i], "principal", metodo, j[i], filtering=True, threshold=85)
            assert list(ids) == [0, 1, 3] and list(ids2) == [0, 1]
            assert len(set(p)) == 3 and q[0] != q[1]
            if nome == "M2":
                assert np.max(abs(p - referencia[i])) < 1e-12
                assert np.max(abs(q - direto[k, :2])) < 1e-12
            # A ordem de A1 e A2 pode mudar inclusive quando A4 liderava.
            chave = (p[:2].argmax(), q.argmax(), int(p.argmin() == 2), int(p.argmax() == 2))
            contagem[chave] += 1
        linhas.extend([nome, *chave, n] for chave, n in sorted(contagem.items()))
    pd.DataFrame(linhas, columns=["metodo", "melhor_do_par_80", "melhor_do_par_85",
                                  "robo_ultimo_80", "robo_primeiro_80", "n"]).to_csv(
        destino / "inversoes.csv", index=False)


def comparar_margens(destino, x, a, pesos, recalculadas):
    preservadas = parcelas(x, np.ones_like(a), pesos)
    lider = np.where(a, preservadas.sum(2), -1).argmax(1)
    troca = lider != recalculadas.sum(2).argmax(1)
    par = a[:, 1] & ~a[:, 2]
    assert troca.sum() == 18261 and (troca & par).sum() == 16483
    linhas = []
    for nome, recorte in [("par", par), ("troca", par & troca)]:
        for regra, p in [("preservadas", preservadas), ("recalculadas", recalculadas)]:
            dif = 100*(p[recorte, 0] - p[recorte, 1]).mean(0)
            linhas.append([nome, recorte.sum(), regra, *dif, dif.sum()])
    pd.DataFrame(linhas, columns=["conjunto", "n", "notas", "custo", "capacidade",
                                  "controle", "dano", "energia", "total"]).to_csv(
        destino / "margens.csv", index=False)


def comparar_energia(destino, x, j, a, pesos, p):
    proporcional = p[:, :, :4].sum(2) / (1 - pesos[:, 4, None])
    # Na matriz recíproca 3 x 3 as médias geométricas das linhas dão o autovetor.
    v = np.exp(np.log(j).mean(axis=1))
    u = np.column_stack([v[:, 0]*v[:, 1], v[:, 3]/v[:, 0], 1/(v[:, 1]*v[:, 3])])**(1/3)
    u /= u.sum(axis=1, keepdims=True)
    dano = u[:, 2]/(1 + v[:, 7])
    w = np.column_stack([u[:, 0], u[:, 1], dano*v[:, 7], dano, np.zeros(len(x))])
    sub = parcelas(x, a, w).sum(axis=2)
    for i in range(0, IT, 100):
        ids, q = run(x[i], "principal", "continuo", j[i], filtering=True, dropenergy=True)
        np.testing.assert_array_equal(ids, np.array([0, 1, 3])[a[i]])
        np.testing.assert_allclose(q, sub[i, a[i]], rtol=0, atol=1e-12)
    mudancas = int((sub.argmax(1) != proporcional.argmax(1)).sum())
    assert mudancas == 674
    linhas = [("referencia", *contar(p.sum(2))),
              ("sem_C4_proporcional", *contar(proporcional)),
              ("sem_C4_submatriz", *contar(sub))]
    pd.DataFrame(linhas, columns=["variante", "Manual", "Mecânico", "Robô"]).to_csv(
        destino / "energia.csv", index=False)
    print("Mudanças de líder entre as duas formas de retirar C4", mudancas)


def executar(destino):
    destino.mkdir(exist_ok=True, parents=True)
    casos_fixos(destino)
    rng = np.random.default_rng(42)
    x = np.empty((IT, 4, 7))
    j = np.empty((IT, 3, 9))
    for i in range(IT):
        x[i], j[i] = amostrar(rng)
    pesos = pesos_m2(j)
    a = elegibilidade(x)
    p = parcelas(x, a, pesos)
    assert contar(p.sum(2)).tolist() == [69062, 27531, 3407]
    comparar_margens(destino, x, a, pesos, p)
    comparar_energia(destino, x, j, a, pesos, p)
    comparar_cortes(destino, x, j, a, pesos, p.sum(2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=Path(__file__).parent / "dados")
    executar(parser.parse_args().saida)

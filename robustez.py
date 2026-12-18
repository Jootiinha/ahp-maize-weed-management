"""Inversão de classificação e testes adicionais da referência principal."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import N, X, amostrar, run
from sensibilidade import METODOS

IT = 100_000
NOMES = N[[0, 1, 3]]


def comparar_c4(destino, seed):
    rng = np.random.default_rng(seed)
    contagem = {m: np.zeros(len(N), dtype=int) for m in METODOS}
    for _ in range(IT):
        x, j = amostrar(rng)
        for metodo in METODOS:
            ids, p = run(x, "principal", metodo, j, filtering=True, dropenergy=True)
            contagem[metodo][ids[p.argmax()]] += 1
    linhas = []
    for metodo in METODOS:
        totais = contagem[metodo][[0, 1, 3]]
        assert totais.sum() == IT
        linhas.append((metodo, *totais))
    tabela = pd.DataFrame(linhas, columns=["metodo", "Manual", "Mecânico", "Robô"])
    tabela.to_csv(destino / "sem_c4.csv", index=False)
    print(tabela.to_string(index=False))


def fronteira(destino):
    linhas = []
    for metodo in METODOS:
        for corte in (80, 80.01, 85):
            ids, p = run(X, "principal", metodo, filtering=True, threshold=corte)
            vetor = np.full(4, np.nan)
            vetor[ids] = p
            linhas.append((metodo, corte, *vetor[[0, 1, 3]], N[ids[p.argmax()]]))
    pd.DataFrame(linhas, columns=["metodo", "controle_minimo", "Manual", "Mecânico",
                                  "Robô", "lider"]).to_csv(destino / "cortes.csv", index=False)


def pesos_m2(julgamentos):
    """Autovetores dos critérios e pesos locais de Q08 nos mesmos sorteios."""
    v = np.exp(np.log(julgamentos).mean(axis=1))
    a = np.ones((len(v), 4, 4))
    ii, kk = np.triu_indices(4, 1)
    a[:, ii, kk] = v[:, :6]
    a[:, kk, ii] = 1 / v[:, :6]
    e, w = np.linalg.eig(a)
    w = np.abs(w[np.arange(len(v)), :, e.real.argmax(axis=1)].real)
    w /= w.sum(1, keepdims=True)
    return np.column_stack((w[:, 0], w[:, 1], w[:, 2] * v[:, 7] / (1 + v[:, 7]),
                             w[:, 2] / (1 + v[:, 7]), w[:, 3]))


def parcelas(x, mascara, pesos, k=36):
    """Contribuições de custo, capacidade, controle, dano e energia em M2."""
    z = x[:, [0, 1, 3], :]
    u = np.stack((1 / z[:, :, 0], z[:, :, 1], z[:, :, 3],
                  1 / z[:, :, 4], 1 / (1 + z[:, :, 5] / k)), axis=2)
    u *= mascara[:, :, None]
    return u / u.sum(axis=1, keepdims=True) * pesos[:, None, :]


def elegibilidade(x):
    z = x[:, [0, 1, 3], :]
    return (z[:, :, 3] >= 80) & (z[:, :, 4] <= 10)


def contar(escores):
    return np.bincount(escores.argmax(1), minlength=3)


def transicoes_m2(destino, dados, julgamentos, pesos, mascara):
    assert mascara[:, 0].all()
    sem = parcelas(dados, np.ones_like(mascara), pesos)
    com = parcelas(dados, mascara, pesos)
    preservado = np.where(mascara, sem.sum(2), -1)
    recalculado = com.sum(2)
    np.testing.assert_array_equal(contar(sem.sum(2)), [30514, 61587, 7899])
    np.testing.assert_array_equal(contar(preservado), [50801, 44014, 5185])
    np.testing.assert_array_equal(contar(recalculado), [69062, 27531, 3407])
    for i in range(0, IT, 100):
        for filtro, alvo in ((False, sem), (True, com)):
            ids, p = run(dados[i], "principal", "continuo", julgamentos[i], filtering=filtro)
            indices = np.flatnonzero(alvo[i].sum(1))
            np.testing.assert_array_equal(np.array([0, 1, 3])[indices], ids)
            np.testing.assert_allclose(alvo[i].sum(1)[indices], p, atol=1e-12)

    transicoes = []
    diferencas = []
    # O manual está sempre presente. Os dois bits indicam mecânico e robô.
    for codigo, grupo in enumerate(["A1", "A1+A2", "A1+A4", "A1+A2+A4"]):
        m = mascara[:, 1].astype(int) + 2 * mascara[:, 2] == codigo
        antes, depois = preservado[m].argmax(1), recalculado[m].argmax(1)
        for i in range(3):
            for j in range(3):
                total = int(((antes == i) & (depois == j)).sum())
                if total:
                    transicoes.append((grupo, NOMES[i], NOMES[j], total))
        if codigo in (1, 2):
            for regra, parc in (("preservado", sem), ("recalculado", com)):
                dif = 100 * (parc[m, 0] - parc[m, codigo]).mean(0)
                diferencas.append((grupo, regra, *dif, dif.sum()))

    pd.DataFrame(transicoes, columns=["elegiveis", "antes", "depois", "n"]).to_csv(
        destino / "transicoes_m2.csv", index=False)
    pd.DataFrame(diferencas, columns=["elegiveis", "regra", "custo", "capacidade", "controle",
                                       "dano", "energia", "total_pp"]).to_csv(
        destino / "margens_m2.csv", index=False)


def variacoes_m2(destino, dados, pesos, mascara):
    linhas = []
    for k, escala in [(36, 1), (18, 1), (72, 1), (36, 0.5)]:
        x = dados.copy()
        x[:, :, 3:5] = X[:, 3:5] + escala * (x[:, :, 3:5] - X[:, 3:5])
        np.testing.assert_array_equal(mascara, elegibilidade(x))
        notas = parcelas(x, mascara, pesos, k).sum(2)
        linhas.append((k, escala, *contar(notas)))
    pd.DataFrame(linhas, columns=["k_MJ_ha", "escala_controle_dano", *NOMES]).to_csv(
        destino / "sensibilidade_m2.csv", index=False)


def comparar_m2(destino, seed):
    rng = np.random.default_rng(seed)
    dados = np.empty((IT, 4, 7))
    julgamentos = np.empty((IT, 3, 9))
    for i in range(IT):
        dados[i], julgamentos[i] = amostrar(rng)
    pesos = pesos_m2(julgamentos)
    mascara = elegibilidade(dados)
    transicoes_m2(destino, dados, julgamentos, pesos, mascara)
    variacoes_m2(destino, dados, pesos, mascara)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=Path(__file__).parent / "dados")
    destino = parser.parse_args().saida
    destino.mkdir(exist_ok=True, parents=True)
    # A reprodução da execução de referência usa a mesma semente nos dois blocos.
    fronteira(destino)
    comparar_m2(destino, 42)
    comparar_c4(destino, 42)

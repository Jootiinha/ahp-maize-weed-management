"""Análises complementares de M2, com a sequência aleatória de modelo.amostrar."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from contrastes_m2 import notas, pesos, util
from modelo import J, X, amostrar


class Sorteios:
    """Varia a dispersão antes de calcular custos, truncar razões e aplicar filtros."""

    def __init__(self, faixa, ruido):
        self.rng = np.random.default_rng(42)
        self.faixa = faixa
        self.ruido = ruido

    def triangular(self, minimo, moda, maximo, size=None):
        valor = self.rng.triangular(minimo, moda, maximo, size)
        if self.faixa == 1:
            return valor
        return moda + self.faixa * (valor - moda)

    def normal(self, media, desvio, size):
        return self.rng.normal(media, desvio * self.ruido, size)


def elegiveis(faixa, ruido):
    rng = Sorteios(faixa, ruido)
    casos = []
    for _ in range(100_000):
        x, j = amostrar(rng)
        if (x[[0, 1, 3], 3] >= 80).all() and (x[[0, 1, 3], 4] <= 10).all():
            casos.append((x, j))
    return tuple(map(np.asarray, zip(*casos)))


def inversoes(x, j):
    par = (x[:, 0, 3] >= 85) & (x[:, 1, 3] >= 85) & (x[:, 3, 3] < 85)
    u = util(x[par])
    g = pesos(j[par], "referencia")
    linha = {"elegiveis80": len(x), "pares": int(par.sum())}
    for modo in ("D", "I"):
        antes = notas(u, g, modo, 3)
        depois = notas(u, g, modo, 2)
        produto = (antes[:, 0] - antes[:, 1]) * (depois[:, 0] - depois[:, 1])
        linha[modo + "_n"] = int((produto < 0).sum())
        linha[modo + "_pct"] = 100 * (produto < 0).mean()
    linha["contraste_pp"] = linha["D_pct"] - linha["I_pct"]
    return linha


def lideranca(x, j):
    for fonte, valores, juizos in [
        ("julgamentos", X[None], j),
        ("desempenhos", x, J[None]),
        ("ambos", x, j),
    ]:
        linha = {"variam": fonte, "n": len(x)}
        for modo in ("D", "I"):
            p = notas(util(valores), pesos(juizos, "Q07"), modo, 3)
            robo = (p[:, 2] > p[:, 0]) & (p[:, 2] > p[:, 1])
            linha[modo + "_n"] = int(robo.sum())
            linha[modo + "_pct"] = 100 * robo.mean()
        yield linha


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, required=True)
    pasta = parser.parse_args().saida
    pasta.mkdir(exist_ok=True, parents=True)
    linhas = []
    for faixa, ruido in [(1, 1), (0.8, 1), (1.2, 1), (1, 0.8), (1, 1.2)]:
        x, j = elegiveis(faixa, ruido)
        resultado = inversoes(x, j)
        if faixa == ruido == 1:
            assert len(x) == 19423 and resultado["pares"] == 10843
            assert resultado["D_n"] == 4603 and resultado["I_n"] == 1031
            fontes = pd.DataFrame(lideranca(x, j))
        linhas.append(dict(fator_triangular=faixa, sigma=0.15 * ruido, **resultado))
    pd.DataFrame(linhas).to_csv(pasta / "m2_amplitudes.csv", index=False)
    fontes.to_csv(pasta / "m2_fontes_trabalho.csv", index=False)

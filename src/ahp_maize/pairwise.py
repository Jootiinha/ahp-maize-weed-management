"""Construção recíproca e conversão específica do modelo, não universal do AHP."""

from itertools import combinations
import numpy as np


def matrix(n, ratios):
    ratios = list(ratios)
    if len(ratios) != n * (n - 1) // 2:
        raise ValueError("Número incorreto de comparações")
    a = np.ones((n, n))
    for (i, j), value in zip(combinations(range(n), 2), ratios, strict=True):
        if not np.isfinite(value) or value <= 0:
            raise ValueError("Comparação deve ser positiva e finita")
        a[i, j], a[j, i] = value, 1 / value
    return a


def convert(values, benefit=False, ordinal=False):
    v = np.asarray(values, dtype=float)
    if v.ndim != 1 or len(v) < 2 or not np.isfinite(v).all() or (v < 0).any():
        raise ValueError("Indicadores inválidos")
    if ordinal:
        levels = sorted(set(v))
        ranks = np.array([levels.index(x) for x in v])
        if not benefit:
            ranks = len(levels) - 1 - ranks
        utility = 9.0 ** (ranks / max(1, len(levels) - 1))
    else:
        if (v <= 0).any():
            raise ValueError(
                "Indicador estritamente positivo requerido; zero apenas no modo ordinal"
            )
        utility = v if benefit else 1 / v
        span = utility.max() / utility.min()
        if span > 9:
            utility = utility ** (np.log(9) / np.log(span))
    ratios = []
    for i, j in combinations(range(len(v)), 2):
        q = max(utility[i], utility[j]) / min(utility[i], utility[j])
        z = 1 if v[i] == v[j] else max(2, min(9, int(q + 0.5)))
        ratios.append(z if utility[i] >= utility[j] else 1 / z)
    return matrix(len(v), ratios)

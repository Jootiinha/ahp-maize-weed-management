import numpy as np


def aggregate(matrices, weights):
    a = np.asarray(matrices, dtype=float)
    w = np.asarray(weights, dtype=float)
    if len(w) != len(a) or not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0:
        raise ValueError("Pesos dos participantes inválidos")
    if not np.isfinite(a).all() or (a <= 0).any():
        raise ValueError("Matrizes inválidas")
    return np.exp(np.tensordot(w / w.sum(), np.log(a), axes=(0, 0)))


def aggregate_hierarchy(matrices, weights):
    return [aggregate([ms[k] for ms in matrices], weights) for k in range(len(matrices[0]))]

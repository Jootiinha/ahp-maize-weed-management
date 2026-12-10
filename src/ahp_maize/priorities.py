import numpy as np


def principal(a):
    a = np.asarray(a, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or not np.isfinite(a).all() or (a <= 0).any():
        raise ValueError("Matriz quadrada positiva finita requerida")
    if not np.allclose(a * a.T, 1) or not np.allclose(np.diag(a), 1):
        raise ValueError("Matriz não recíproca")
    values, vectors = np.linalg.eig(a)
    i = values.real.argmax()
    w = abs(vectors[:, i].real)
    return float(values[i].real), w / w.sum()


def synthesize(matrices, indicators):
    from .consistency import consistency

    entries = [consistency(a) for a in matrices]
    c = np.array(entries[0]["weights"])
    branches = [np.ones(1)] + [np.array(x["weights"]) for x in entries[1:4]]
    counters = [0] * 4
    g = []
    for item in indicators:
        p = item["parent"]
        g.append(c[p] * branches[p][counters[p]])
        counters[p] += 1
    local = np.array([x["weights"] for x in entries[4:]])
    return {
        "criteria": c.tolist(),
        "global": g,
        "local": local.tolist(),
        "priorities": (np.array(g) @ local).tolist(),
        "matrices": entries,
    }

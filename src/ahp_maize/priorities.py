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
    branches = []
    offset = 1
    for parent in range(len(c)):
        count = sum(item["parent"] == parent for item in indicators)
        if count == 1:
            branches.append(np.ones(1))
        else:
            branches.append(np.array(entries[offset]["weights"]))
            offset += 1
    counters = [0] * len(c)
    g = []
    for item in indicators:
        p = item["parent"]
        g.append(c[p] * branches[p][counters[p]])
        counters[p] += 1
    local = np.array([x["weights"] for x in entries[offset:]])
    return {
        "criteria": c.tolist(),
        "global": g,
        "local": local.tolist(),
        "priorities": (np.array(g) @ local).tolist(),
        "matrices": entries,
    }

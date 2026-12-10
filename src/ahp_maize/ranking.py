import numpy as np


def rank(priorities, labels):
    p = np.asarray(priorities)
    return [
        {
            "alternative": labels[i],
            "priority": float(p[i]),
            "position": 1 + int(np.count_nonzero(p > p[i] + 1e-12)),
        }
        for i in np.argsort(-p, kind="stable")
    ]

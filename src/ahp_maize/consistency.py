from itertools import combinations
import numpy as np
from .priorities import principal

RI = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def consistency(a):
    eigenvalue, w = principal(a)
    n = len(a)
    if n not in RI:
        raise ValueError("Índice aleatório não cadastrado")
    ci = max(0.0, (eigenvalue - n) / (n - 1)) if n > 1 else 0.0
    triads = sorted(
        [
            {"indices": [i, j, k], "log_residual": float(abs(np.log(a[i, j] * a[j, k] / a[i, k])))}
            for i, j, k in combinations(range(n), 3)
        ],
        key=lambda x: x["log_residual"],
        reverse=True,
    )
    return {
        "eigenvalue": eigenvalue,
        "weights": w.tolist(),
        "ci": ci,
        "ri": RI[n],
        "cr": ci / RI[n] if RI[n] else 0.0,
        "by_construction": n <= 2,
        "triads": triads,
    }

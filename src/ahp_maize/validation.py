import math
import numpy as np


def number(value, location=""):
    if isinstance(value, bool) or value is None:
        raise ValueError(f"Valor vazio/inválido em {location}")
    try:
        result = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Número inválido em {location}: {value}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Número não finito em {location}")
    return result


def saaty(value):
    value = number(value)
    if not any(
        math.isclose(value, x, rel_tol=1e-9)
        for x in [*range(1, 10), *[1 / x for x in range(2, 10)]]
    ):
        raise ValueError(f"Razão fora da escala de Saaty: {value}")
    return value


def eligibility(performance, limits, indicators=None):
    if not limits:
        return [True] * performance.shape[1]
    if indicators is not None:
        ids = [s["id"] for s in indicators]
        if "S31" not in ids or "S32" not in ids:
            return [True] * performance.shape[1]
        control, damage = ids.index("S31"), ids.index("S32")
    else:
        control, damage = 3, 4
    return (
        (performance[control] >= limits["min_control"])
        & (performance[damage] <= limits["max_damage"])
    ).tolist()


def validate_performance(data, config):
    a = np.array(data, dtype=float)
    if (
        a.shape != (len(config["indicators"]), len(config["alternatives"]))
        or not np.isfinite(a).all()
        or (a < 0).any()
    ):
        raise ValueError("Dimensões de desempenho incompatíveis ou valores não finitos/negativos")
    for row, spec in zip(a, config["indicators"], strict=True):
        if not spec["ordinal"] and (row <= 0).any():
            raise ValueError(f"Zero indevido em {spec['id']}")
        if spec["unit"] == "%" and (row > 100).any():
            raise ValueError("Percentuais acima de 100")
    return a

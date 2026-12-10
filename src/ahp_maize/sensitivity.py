from itertools import combinations
import numpy as np
from .aggregation import aggregate_hierarchy
from .priorities import synthesize, principal
from .pairwise import convert
from .validation import eligibility


def criteria_sensitivity(result, config):
    c = np.array(result["criteria"])
    g = np.array(result["global"])
    local = np.array(result["local"])
    p = np.array(result["priorities"])
    branches = np.array(
        [
            sum(g[i] * local[i] for i, s in enumerate(config["indicators"]) if s["parent"] == k)
            / c[k]
            for k in range(len(c))
        ]
    )
    output = []
    if len(c) == 1:
        return output
    for k in range(len(c)):
        base = (p - c[k] * branches[k]) / (1 - c[k])
        slope = branches[k] - base
        crossings = []
        for i, j in combinations(range(len(p)), 2):
            if abs(slope[i] - slope[j]) > 1e-14:
                x = (base[j] - base[i]) / (slope[i] - slope[j])
                if 0 < x < 1:
                    crossings.append({"weight": float(x), "pair": [i, j]})
        cuts = sorted({0.0, 1.0, *[v["weight"] for v in crossings]})
        intervals = [
            {"start": a, "end": b, "leader": int(np.argmax(base + (a + b) / 2 * slope))}
            for a, b in zip(cuts[:-1], cuts[1:])
        ]
        merged = []
        for interval in intervals:
            if merged and merged[-1]["leader"] == interval["leader"]:
                merged[-1]["end"] = interval["end"]
            else:
                merged.append(interval.copy())
        intervals = merged
        xs = np.linspace(0, 1, config["sensitivity"]["points"])
        output.append(
            {
                "criterion": k,
                "weights": xs.tolist(),
                "priorities": (base + xs[:, None] * slope).tolist(),
                "crossings": crossings,
                "leadership": intervals,
                "relative": [
                    {
                        "factor": f,
                        "weight": float(min(1, c[k] * f)),
                        "priorities": (base + min(1, c[k] * f) * slope).tolist(),
                    }
                    for f in config["sensitivity"]["relative"]
                ],
            }
        )
    return output


def indicator_sensitivity(result, data, config):
    out = []
    if config.get("profile", "maize") != "maize":
        for k, spec in enumerate(config["indicators"]):
            for a in range(data.shape[1]):
                for factor in config["sensitivity"]["indicator_factors"]:
                    d = data.copy()
                    d[k, a] *= factor
                    if spec["unit"] == "%" and d[k, a] > 100:
                        continue
                    local = np.array(result["local"])
                    local[k] = principal(convert(d[k], spec["benefit"], spec["ordinal"]))[1]
                    out.append(
                        {
                            "indicator": spec["id"],
                            "alternative": a,
                            "factor": factor,
                            "value": float(d[k, a]),
                            "priorities": (np.array(result["global"]) @ local).tolist(),
                            "eligible": eligibility(
                                d, config.get("eligibility", {}), config["indicators"]
                            ),
                            "method": "computed replacement of affected matrix",
                        }
                    )
        return out
    for k in range(7):
        for a in [2, 3] if k == 0 else [3]:
            values = [data[k, a] * factor for factor in config["sensitivity"]["indicator_factors"]]
            if a == 3:
                values += (
                    config["sensitivity"]
                    .get("absolute_robot_values", {})
                    .get(config["indicators"][k]["id"], [])
                )
            for value in sorted(set(values)):
                # Percentual não extrapola o domínio físico de 0–100%.
                if k in (3, 4) and not 0 < value <= 100:
                    continue
                factor = value / data[k, a] if data[k, a] else 1.0
                d = data.copy()
                d[k, a] = value
                spec = config["indicators"][k]
                local = np.array(result["local"])
                local[k] = principal(convert(d[k], spec["benefit"], spec["ordinal"]))[1]
                p = np.array(result["global"]) @ local
                out.append(
                    {
                        "indicator": spec["id"],
                        "alternative": a,
                        "factor": factor,
                        "value": float(d[k, a]),
                        "priorities": p.tolist(),
                        "eligible": eligibility(d, config["eligibility"]),
                        "method": "computed replacement of affected matrix; complementary scenario",
                    }
                )
    # Decomposed economic assumptions are varied separately, without changing the input sheet.
    base_components = robot_cost(config)
    for component in ["depreciation", "maintenance"]:
        for factor in config["sensitivity"]["indicator_factors"]:
            value = data[0, 3] + base_components[component] * (factor - 1)
            d = data.copy()
            d[0, 3] = value
            local = np.array(result["local"])
            local[0] = principal(convert(d[0]))[1]
            out.append(
                {
                    "indicator": component,
                    "alternative": 3,
                    "factor": factor,
                    "value": float(value),
                    "priorities": (np.array(result["global"]) @ local).tolist(),
                    "eligible": eligibility(d, config["eligibility"]),
                    "method": "cost delta around workbook value",
                }
            )
    return out


def robot_cost(config):
    if "robot_cost_components" in config:
        return dict(config["robot_cost_components"])
    if "robot" not in config:
        return {}
    r = config["robot"]
    return {
        "labor": r["labor_brl_ha"],
        "depreciation": (r["construction_brl"] - r["residual_brl"]) / r["life_ha"],
        "maintenance": r["maintenance_brl_ha"],
        "electricity": r["battery_v"]
        * r["battery_ah"]
        / 1000
        / r["grid_efficiency"]
        * r["recharges_ha"]
        * r["tariff_brl_kwh"],
    }


def participant_sensitivity(matrices, config, weights):
    out = []
    for excluded in range(len(matrices)):
        w = np.array(weights, dtype=float)
        w[excluded] = 0
        if w.sum() > 0:
            out.append(
                {
                    "scenario": f"exclude {config['participants'][excluded]}",
                    "weights": w.tolist(),
                    "priorities": synthesize(
                        aggregate_hierarchy(matrices, w), config["indicators"]
                    )["priorities"],
                }
            )
    for i in range(len(matrices)):
        for factor in config["sensitivity"]["relative"]:
            w = np.array(weights, dtype=float)
            w[i] *= factor
            out.append(
                {
                    "scenario": f"{config['participants'][i]} × {factor}",
                    "weights": w.tolist(),
                    "priorities": synthesize(
                        aggregate_hierarchy(matrices, w), config["indicators"]
                    )["priorities"],
                }
            )
    return out

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7"]


def figures(results, matrices, performance, sensitivities, costs, config, target, language):
    target.mkdir(parents=True, exist_ok=True)
    en = language == "en"
    labels = config["alternatives_en" if en else "alternatives"]
    criteria = config["criteria_en" if en else "criteria"]
    group = results[-1]
    plt.rcParams.update(
        {"font.family": "DejaVu Serif", "font.size": 9, "axes.prop_cycle": plt.cycler(color=COLORS)}
    )

    def save(name, fig):
        fig.tight_layout()
        for fmt in ["png", "pdf", "svg"]:
            fig.savefig(target / f"{name}.{fmt}", dpi=300)
        plt.close(fig)

    def bars(name, names, values, ylabel):
        fig, ax = plt.subplots(figsize=(6.8, 3.5))
        ax.bar(names, values, color=[COLORS[i % 4] for i in range(len(names))])
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", labelrotation=25)
        save(name, fig)

    bars(
        "criteria_weights",
        criteria,
        np.array(group["criteria"]) * 100,
        ("Weight (%)" if en else "Peso (%)") if en else "Peso (%)",
    )
    names = [x["id"] for x in config["indicators"]]
    bars(
        "global_weights",
        names,
        np.array(group["global"]) * 100,
        ("Weight (%)" if en else "Peso (%)"),
    )
    bars(
        "local_weights",
        names,
        [
            group["global"][i] / group["criteria"][x["parent"]] * 100
            for i, x in enumerate(config["indicators"])
        ],
        ("Local weight (%)" if en else "Peso local (%)"),
    )
    bars(
        "final_ranking",
        labels,
        np.array(group["priorities"]) * 100,
        "Priority (%)" if en else "Prioridade (%)",
    )
    if config.get("profile", "maize") == "maize":
        bars("economic_comparison", labels, performance[0], "BRL/ha")
    if costs:
        bars("robot_cost", list(costs), list(costs.values()), "BRL/ha")
    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    ax.axis("off")
    ax.text(0.5, 0.95, config.get("definition", {}).get("title", "AHP"), ha="center")
    for k, name in enumerate(criteria):
        x = (k + 0.5) / len(criteria)
        ax.annotate(name, (x, 0.65), (0.5, 0.9), ha="center", arrowprops={"arrowstyle": "->"})
        ax.text(
            x,
            0.4,
            " / ".join(s["id"] for s in config["indicators"] if s["parent"] == k),
            ha="center",
        )
    ax.text(0.5, 0.1, " | ".join(labels), ha="center")
    save("hierarchy", fig)
    fig, axes = plt.subplots(
        (len(config["indicators"]) + 1) // 2,
        2,
        figsize=(7, 2.5 * ((len(config["indicators"]) + 1) // 2)),
        squeeze=False,
    )
    for k, spec in enumerate(config["indicators"]):
        ax = axes.flat[k]
        ax.bar(labels, performance[k], color=COLORS)
        ax.set_title(spec["id"] + " (" + spec["unit"] + ")")
        ax.tick_params(axis="x", labelrotation=20)
    for ax in list(axes.flat)[len(config["indicators"]) :]:
        ax.axis("off")
    save("performance", fig)
    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    for i, r in enumerate(results):
        ax.plot(
            labels,
            np.array(r["priorities"]) * 100,
            marker="o",
            label=(config["participants"] + ["Grupo"])[i],
        )
    ax.set_ylabel("Priority (%)" if en else "Prioridade (%)")
    ax.legend()
    save("participants", fig)
    fig, axes = plt.subplots(
        1,
        len(config["participants"]),
        figsize=(max(4, 2.4 * len(config["participants"])), 3.2),
        sharey=True,
        squeeze=False,
    )
    axes = list(axes.flat)
    for i, ax in enumerate(axes):
        ax.bar(range(len(labels)), np.array(results[i]["priorities"]) * 100, color=COLORS)
        ax.set_xticks(range(len(labels)), labels, rotation=40, ha="right")
        ax.set_title(config["participants"][i])
    axes[0].set_ylabel("Prioridade (%)" if not en else "Priority (%)")
    save("individual_ranking", fig)
    bars(
        "consistency",
        [str(i + 1) for i in range(len(group["matrices"]))],
        [m["cr"] * 100 for m in group["matrices"]],
        "CR (%)",
    )
    for k, scenario in enumerate(sensitivities["criteria"]):
        fig, ax = plt.subplots(figsize=(6.8, 3.5))
        for j, label in enumerate(labels):
            ax.plot(
                np.array(scenario["weights"]) * 100,
                np.array(scenario["priorities"])[:, j] * 100,
                label=label,
            )
        ax.axvline(group["criteria"][k] * 100, color="gray", ls="--")
        ax.set_xlabel(criteria[k] + " (%)")
        ax.set_ylabel("Priority (%)" if en else "Prioridade (%)")
        ax.legend()
        save(f"sensitivity_{k}", fig)
    for spec in config["indicators"]:
        selected = [
            x
            for x in sensitivities["indicators"]
            if x["indicator"] == spec["id"]
            and x["alternative"] == (3 if config.get("profile", "maize") == "maize" else 0)
        ]
        fig, ax = plt.subplots(figsize=(6.8, 3.5))
        for j, label in enumerate(labels):
            ax.plot(
                [s["value"] for s in selected],
                [s["priorities"][j] * 100 for s in selected],
                marker="o",
                label=label,
            )
        ax.set_xlabel(spec["id"] + " (" + spec["unit"] + ")")
        ax.set_ylabel("Priority (%)" if en else "Prioridade (%)")
        ax.legend()
        save("indicator_" + spec["id"], fig)
    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    for j, label in enumerate(labels):
        ax.plot(
            [x["priorities"][j] * 100 for x in sensitivities["participants"]],
            label=label,
            marker="o",
        )
    ax.set_xlabel("Cenário de pesos dos participantes" if not en else "Participant weight scenario")
    ax.set_ylabel("Prioridade (%)" if not en else "Priority (%)")
    ax.legend()
    save("participant_sensitivity", fig)
    for p, ms in enumerate(matrices):
        fig, axes = plt.subplots(
            (len(ms) + 3) // 4, 4, figsize=(8, 2 * ((len(ms) + 3) // 4)), squeeze=False
        )
        for k, a in enumerate(ms):
            ax = axes.flat[k]
            ax.imshow(np.log(a), cmap="BrBG", vmin=-np.log(9), vmax=np.log(9))
            ax.set_title(str(k + 1))
            ax.set_xticks(range(len(a)))
            ax.set_yticks(range(len(a)))
        for ax in list(axes.flat)[len(ms) :]:
            ax.axis("off")
        save(f"matrices_{p}", fig)

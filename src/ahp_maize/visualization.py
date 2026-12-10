from textwrap import fill

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.container import BarContainer
import numpy as np

# Stable category colors across bars, lines and panels (offline fonts only).
COLORS = ["#42799A", "#C18B40", "#428775", "#9373A4"]
INK = "#273744"
RULE = "#DCE3E8"


def figures(results, matrices, performance, sensitivities, costs, config, target, language):
    # Keep publication styling local, including when invoked by the web interface.
    with plt.rc_context():
        _figures(results, matrices, performance, sensitivities, costs, config, target, language)


def _figures(results, matrices, performance, sensitivities, costs, config, target, language):
    target.mkdir(parents=True, exist_ok=True)
    en = language == "en"
    labels = config["alternatives_en" if en else "alternatives"]
    criteria = config["criteria_en" if en else "criteria"]
    group = results[-1]
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": RULE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "axes.titlepad": 14,
            "axes.axisbelow": True,
            "axes.prop_cycle": plt.cycler(color=COLORS),
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "lines.linewidth": 2,
            "lines.markersize": 4,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )

    def save(name, fig):
        for ax in fig.axes:
            if ax.axison and not ax.images:
                for container in ax.containers:
                    if isinstance(container, BarContainer):
                        ax.bar_label(
                            container,
                            fmt="%.4g" if name == "performance" else "%.1f",
                            padding=5,
                            fontsize=9,
                            color=INK,
                        )
                ax.grid(axis="y", color=RULE, linewidth=0.6)
                ax.margins(y=0.16)
                legend = ax.get_legend()
                if legend is not None:
                    handles, labels = ax.get_legend_handles_labels()
                    ax.legend(
                        handles,
                        labels,
                        loc="upper center",
                        bbox_to_anchor=(0.5, -0.26),
                        ncol=min(2, len(labels)),
                    )
        fig.tight_layout(pad=1.4)
        for fmt in ["png", "pdf", "svg"]:
            fig.savefig(target / f"{name}.{fmt}", dpi=300)
        plt.close(fig)

    def bars(name, names, values, ylabel):
        fig, ax = plt.subplots(figsize=(6.8, 3.5))
        ax.bar(
            range(len(names)),
            values,
            width=0.62,
            color=[COLORS[i % len(COLORS)] for i in range(len(names))],
            alpha=0.85,
            linewidth=0,
        )
        ax.set_xticks(range(len(names)), [fill(str(n), 18) for n in names])
        ax.set_ylabel(ylabel)
        ax.spines["left"].set_visible(False)
        if name == "consistency":
            ax.axhline(
                config["consistency_limit"] * 100,
                color=INK,
                ls="--",
                lw=1,
                label="RC máximo" if not en else "CR limit",
            )
            ax.legend()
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
    # Three-level tree: criterion panels retain all indicators, with no implied
    # one-to-one assignment between criteria and the shared alternatives.
    fig, ax = plt.subplots(figsize=(max(8, 2.5 * len(criteria)), 5.2))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    positions = [(k + 0.5) / len(criteria) for k in range(len(criteria))]
    ax.plot([0.5, 0.5], [0.86, 0.75], color=RULE, lw=1.3)
    ax.plot([positions[0], positions[-1]], [0.75, 0.75], color=RULE, lw=1.3)
    for x in positions:
        ax.annotate(
            "", (x, 0.67), (x, 0.75), arrowprops={"arrowstyle": "->", "color": INK, "lw": 1}
        )
    title = config.get("definition", {}).get("title", "AHP")
    ax.text(
        0.5,
        0.9,
        fill(title, 65),
        ha="center",
        va="center",
        weight="bold",
        fontsize=12,
        bbox={"boxstyle": "round,pad=0.8", "fc": "#EDF3F7", "ec": COLORS[0], "lw": 1},
    )
    for k, (x, name) in enumerate(zip(positions, criteria)):
        indicators = [s for s in config["indicators"] if s["parent"] == k]
        content = "\n\n".join(
            fill(s["id"] + " · " + s.get("name_en" if en else "name", s["id"]), 22)
            for s in indicators
        )
        ax.text(
            x,
            0.61,
            fill(name, 20),
            ha="center",
            va="center",
            weight="bold",
            color=COLORS[k % len(COLORS)],
            fontsize=11,
        )
        ax.text(
            x,
            0.42,
            content,
            ha="center",
            va="center",
            fontsize=9,
            bbox={"boxstyle": "round,pad=0.8", "fc": "#F5F7F9", "ec": RULE},
        )
    ax.text(
        0.5,
        0.19,
        "Alternatives evaluated under every indicator"
        if en
        else "Alternativas avaliadas em todos os indicadores",
        ha="center",
        fontsize=9,
    )
    ax.text(
        0.5,
        0.08,
        "   ·   ".join(labels),
        ha="center",
        va="center",
        weight="bold",
        bbox={"boxstyle": "round,pad=0.8", "fc": "#EDF3F7", "ec": RULE},
    )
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
            label=(config["participants"] + ["Group" if en else "Grupo"])[i],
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
        ax.axvline(
            group["criteria"][k] * 100,
            color=INK,
            ls="--",
            lw=1,
            label="Reference weight" if en else "Peso de referência",
        )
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

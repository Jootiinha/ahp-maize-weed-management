"""Gera a figura da hierarquia AHP em PDF, SVG e PNG."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import FancyBboxPatch

PROJECT_DIR = Path(__file__).resolve().parents[1]


def generate_hierarchy(output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(context="paper", style="white", font="DejaVu Sans")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.set(xlim=(0, 10), ylim=(0, 4.5))
    ax.axis("off")
    colors = sns.color_palette("colorblind", 4)

    def box(x, y, w, h, label, color="#344054", fs=10):
        ax.add_patch(
            FancyBboxPatch(
                (x - w / 2, y - h / 2),
                w,
                h,
                boxstyle="round,pad=0.025,rounding_size=0.08",
                facecolor=(*color, 0.10) if not isinstance(color, str) else "#f4f6f8",
                edgecolor=color,
                linewidth=1.1,
                zorder=2,
            )
        )
        ax.text(x, y, label, ha="center", va="center", fontsize=fs, zorder=3)

    def line(x, y, X, Y):
        ax.plot([x, X], [y, Y], color="#667085", lw=0.9, zorder=1)

    xs = [1.25, 3.75, 6.25, 8.75]
    box(
        5,
        4.05,
        6.5,
        0.65,
        "Objetivo: selecionar a tecnologia de manejo\nde plantas daninhas no milho",
        fs=11,
    )
    line(5, 3.725, 5, 3.48)
    line(xs[0], 3.48, xs[-1], 3.48)
    for i, (x, c, subs) in enumerate(
        zip(
            xs,
            ["C1 — Econômico", "C2 — Operacional", "C3 — Agronômico", "C4 — Ambiental"],
            [
                ["S11 Custo total"],
                ["S21 Capacidade", "S22 Trabalho humano"],
                ["S31 Eficácia de controle", "S32 Danos ao milho"],
                ["S41 Energia final", "S42 Herbicidas"],
            ],
        )
    ):
        line(x, 3.48, x, 3.2)
        box(x, 2.95, 2.3, 0.5, c, colors[i])
        line(x, 2.7, x, 2.4)
        box(x, 2.0, 2.3, 0.8, "\n".join(subs), colors[i], 9.5)
        line(x, 1.6, x, 1.35)
    line(xs[0], 1.35, xs[-1], 1.35)
    line(5, 1.35, 5, 1.1)
    ax.text(
        5,
        0.98,
        "Cada subcritério avalia todas as quatro alternativas",
        ha="center",
        va="center",
        fontsize=10,
    )
    line(5, 0.85, 5, 0.74)
    line(xs[0], 0.74, xs[-1], 0.74)
    for x, t in zip(xs, ["A1 — Manual", "A2 — Mecânico", "A3 — Químico", "A4 — Robô"]):
        line(x, 0.74, x, 0.60)
        box(x, 0.34, 2.3, 0.52, t, fs=10)
    fig.subplots_adjust(left=0.015, right=0.985, top=0.98, bottom=0.02)
    for ext in ["pdf", "svg", "png"]:
        fig.savefig(
            output_dir / f"hierarquia_ahp.{ext}",
            dpi=600,
            bbox_inches="tight",
            pad_inches=0.05,
        )
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--saida",
        type=Path,
        default=PROJECT_DIR / "figuras",
        help="Pasta de saída da figura da hierarquia.",
    )
    args = parser.parse_args()
    generate_hierarchy(args.saida)


if __name__ == "__main__":
    main()

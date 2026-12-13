"""Reproduz os CSVs e as figuras da análise AHP do artigo."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import seaborn as sns

PROJECT_DIR = Path(__file__).resolve().parents[1]
PARTICIPANTS = ["Joao", "Henrique", "Luiz"]
PROFILES = ["P1", "P2", "P3", "Grupo"]
BLOCKS = [(1, 6, 4), (7, 7, 2), (8, 8, 2), (9, 9, 2)] + [
    (10 + 6 * i, 15 + 6 * i, 4) for i in range(7)
]
MATRIX_NAMES = [
    "Critérios",
    "Operacional",
    "Agronômico",
    "Ambiental",
    "Custo",
    "Capacidade",
    "Trabalho",
    "Controle",
    "Danos",
    "Energia",
    "Herbicidas",
]
ALTERNATIVES = ["Manual", "Mecânica", "Química", "Robô"]

# Premissas da sensibilidade preservadas da versão fornecida.
SENSITIVITY_PERFORMANCE = np.array(
    [
        [450, 450, 376.43, 153.93],
        [0.125, 0.3333, 1, 0.1667],
        [24, 8, 2, 8],
        [90, 85, 90, 95],
        [4, 10, 3, 3],
        [0, 720, 216, 5.4],
        [0, 0, 1.1, 0],
    ]
)


def read_matrices(workbook_path):
    """Lê as comparações registradas, sem modificar a planilha."""
    workbook = openpyxl.load_workbook(workbook_path, data_only=True)
    try:
        participant_matrices = []
        for sheet in PARTICIPANTS:
            rows = {
                int(row[0][1:]): row
                for row in workbook[sheet].values
                if isinstance(row[0], str)
                and row[0].startswith("Q")
                and row[0][1:].isdigit()
            }
            if set(rows) != set(range(1, 52)):
                raise ValueError(f"{sheet}: esperadas as questões Q01 a Q51.")
            profile_matrices = []
            for first, last, size in BLOCKS:
                matrix = np.ones((size, size))
                pairs = [(i, j) for i in range(size) for j in range(i + 1, size)]
                for question, (i, j) in zip(range(first, last + 1), pairs):
                    _, left, right, choice, intensity, *_ = rows[question]
                    if (
                        choice not in [left, right, "Igual"]
                        or not isinstance(intensity, (int, float))
                        or not 1 <= intensity <= 9
                    ):
                        raise ValueError(
                            f"{sheet}, Q{question:02}: comparação inválida."
                        )
                    value = (
                        1
                        if choice == "Igual"
                        else intensity
                        if choice == left
                        else 1 / intensity
                    )
                    matrix[i, j] = value
                    matrix[j, i] = 1 / value
                profile_matrices.append(matrix)
            participant_matrices.append(profile_matrices)
        return participant_matrices
    finally:
        workbook.close()


def priorities(matrix):
    """Calcula o autovetor principal e a razão de consistência da matriz."""
    eigenvalues, eigenvectors = np.linalg.eig(matrix)
    index = np.argmax(eigenvalues.real)
    weights = np.abs(eigenvectors[:, index].real)
    consistency = (
        max(0, (eigenvalues[index].real - len(matrix)) / (len(matrix) - 1) / 0.9)
        if len(matrix) == 4
        else 0
    )
    return weights / weights.sum(), consistency


def calculate(matrices):
    """Combina os pesos dos critérios com as prioridades locais das alternativas."""
    estimates = [priorities(matrix) for matrix in matrices]
    criteria_weights = estimates[0][0]
    global_weights = np.r_[
        criteria_weights[0],
        criteria_weights[1] * estimates[1][0],
        criteria_weights[2] * estimates[2][0],
        criteria_weights[3] * estimates[3][0],
    ]
    local_priorities = np.array([estimate[0] for estimate in estimates[4:]])
    return (
        criteria_weights,
        global_weights,
        local_priorities,
        global_weights @ local_priorities,
        [estimate[1] for estimate in estimates],
    )


def export_tables(participant_matrices, group_matrices, results, results_dir):
    """Exporta as matrizes e as prioridades individuais e agregadas."""
    results_dir.mkdir(parents=True, exist_ok=True)
    with open(results_dir / "matrizes.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["perfil", "matriz", "linha", "coluna", "valor"])
        for name, profile_matrices in zip(
            PROFILES, participant_matrices + [group_matrices]
        ):
            for label, matrix in zip(MATRIX_NAMES, profile_matrices):
                for i, j in np.ndindex(matrix.shape):
                    writer.writerow([name, label, i + 1, j + 1, matrix[i, j]])
    with open(
        results_dir / "resultados.csv", "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["perfil", *ALTERNATIVES])
        writer.writerows(
            [[profile, *result[3]] for profile, result in zip(PROFILES, results)]
        )


def save_figure(fig, name, figures_dir):
    fig.tight_layout()
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(figures_dir / f"{name}.{ext}", dpi=600, bbox_inches="tight")
    plt.close(fig)


def plot_bars(labels, values, name, ylabel, palette, figures_dir):
    fig, ax = plt.subplots(figsize=(5.1, 3.0))
    sns.barplot(
        x=labels, y=values * 100, hue=labels, palette=palette, legend=False, ax=ax
    )
    for cont in ax.containers:
        ax.bar_label(
            cont,
            labels=[f"{v:.2f}%".replace(".", ",") for v in cont.datavalues],
            padding=3,
            fontsize=10,
        )
    ax.set(xlabel="", ylabel=ylabel, ylim=(0, max(values) * 125))
    sns.despine(ax=ax)
    save_figure(fig, name, figures_dir)


def plot_results(result, figures_dir):
    """Gera pesos, ranking e sensibilidade aos pesos nos três formatos."""
    criteria_weights, global_weights, local_priorities, ranking, _cr = result
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="paper", font="serif", font_scale=1.15)
    colors = sns.color_palette("colorblind", 4)
    criteria = ["Econômico", "Operacional", "Agronômico", "Ambiental"]
    plot_bars(
        ALTERNATIVES, ranking, "ranking", "Prioridade global (%)", colors, figures_dir
    )
    plot_bars(
        criteria,
        criteria_weights,
        "pesos",
        "Peso do critério (%)",
        sns.color_palette("muted", 4),
        figures_dir,
    )
    # variar peso principal e redistribuir proporcionalmente os demais
    criteria_priorities = np.array(
        [
            local_priorities[0],
            global_weights[1:3] @ local_priorities[1:3] / criteria_weights[1],
            global_weights[3:5] @ local_priorities[3:5] / criteria_weights[2],
            global_weights[5:7] @ local_priorities[5:7] / criteria_weights[3],
        ]
    )
    xs = np.linspace(0, 1, 1001)
    for k in range(4):
        base = (ranking - criteria_weights[k] * criteria_priorities[k]) / (
            1 - criteria_weights[k]
        )
        ys = xs[:, None] * criteria_priorities[k] + (1 - xs[:, None]) * base
        changes = np.where(np.diff(np.argmax(ys, axis=1)) != 0)[0]
        print(
            "sens",
            k,
            [
                (
                    xs[i],
                    ALTERNATIVES[np.argmax(ys[i])],
                    ALTERNATIVES[np.argmax(ys[i + 1])],
                )
                for i in changes
            ],
        )
        fig, ax = plt.subplots(figsize=(5.1, 3.0))
        for j in range(4):
            sns.lineplot(
                x=xs * 100,
                y=ys[:, j] * 100,
                ax=ax,
                label=ALTERNATIVES[j],
                color=colors[j],
                linestyle=["-", "--", "-.", ":"][j],
                linewidth=1.8,
            )
        ax.axvline(
            criteria_weights[k] * 100,
            linestyle="--",
            color="0.35",
            linewidth=1,
            label=f"Base: {criteria_weights[k] * 100:.2f}%".replace(".", ","),
        )
        for i in changes:
            j1 = np.argmax(ys[i])
            x = xs[i] * 100
            y = ys[i, j1] * 100
            ax.scatter(x, y, color="black", s=15, zorder=5)
            ax.annotate(
                f"{x:.1f}%".replace(".", ","),
                (x, y),
                xytext=(5, 8),
                textcoords="offset points",
                fontsize=9,
            )
        ax.set(
            xlabel=f"Peso do critério {criteria[k].lower()} (%)",
            ylabel="Prioridade global (%)",
            xlim=(0, 100),
        )
        ax.legend(
            ncol=3,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.23),
            frameon=False,
            fontsize=9,
        )
        sns.despine(ax=ax)
        save_figure(fig, f"sens{k}", figures_dir)


def convert(values, benefit):
    utility = values if benefit else 1 / values
    exponent = (
        min(1, np.log(9) / np.log(max(utility) / min(utility)))
        if max(utility) > min(utility)
        else 1
    )
    matrix = np.ones((4, 4))
    for i, j in np.ndindex((4, 4)):
        if i < j:
            ratio = (utility[i] / utility[j]) ** exponent
            intensity = (
                1
                if ratio == 1
                else max(2, min(9, int(np.floor(max(ratio, 1 / ratio) + 0.5))))
            )
            matrix[i, j] = intensity if ratio >= 1 else 1 / intensity
            matrix[j, i] = 1 / matrix[i, j]
    return matrix


def print_input_sensitivity(result):
    """Preserva os cenários e premissas de desempenho do script fornecido."""
    _c, global_weights, local_priorities, _r, _cr = result
    for k, values in [
        (0, [153.93, 176.93, 450, 600]),
        (1, [0.125, 0.1667, 0.3333, 1]),
        (3, [80, 85, 90, 95]),
    ]:
        print("input sensitivity", k)
        for value in values:
            performance = SENSITIVITY_PERFORMANCE[k].copy()
            performance[3] = value
            matrix = convert(performance, k in [1, 3])
            modified_local = local_priorities.copy()
            modified_local[k] = priorities(matrix)[0]
            print(value, global_weights @ modified_local, priorities(matrix)[1])


def run(workbook_path, figures_dir, results_dir):
    participant_matrices = read_matrices(workbook_path)
    group_matrices = [
        np.exp(
            np.mean(np.log([profile[i] for profile in participant_matrices]), axis=0)
        )
        for i in range(11)
    ]
    results = [
        calculate(profile) for profile in participant_matrices + [group_matrices]
    ]
    criteria_weights, global_weights, local_priorities, ranking, _cr = results[-1]
    print(
        "criteria",
        criteria_weights,
        "sub",
        global_weights,
        "rank",
        ranking,
        "CR",
        np.array([x[4] for x in results]).T,
    )
    print("individual", [x[3] for x in results])
    print("local", local_priorities)
    export_tables(participant_matrices, group_matrices, results, results_dir)
    plot_results(results[-1], figures_dir)
    print_input_sensitivity(results[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dados",
        type=Path,
        default=PROJECT_DIR / "dados" / "Coleta_AHP_ajustada.xlsx",
        help="Planilha de coleta de entrada.",
    )
    parser.add_argument(
        "--figuras",
        type=Path,
        default=PROJECT_DIR / "figuras",
        help="Pasta de saída dos gráficos.",
    )
    parser.add_argument(
        "--resultados",
        type=Path,
        default=PROJECT_DIR / "resultados",
        help="Pasta de saída dos CSVs.",
    )
    args = parser.parse_args()
    if not args.dados.is_file():
        parser.error(f"Planilha não encontrada: {args.dados}")
    run(args.dados, args.figuras, args.resultados)


if __name__ == "__main__":
    main()

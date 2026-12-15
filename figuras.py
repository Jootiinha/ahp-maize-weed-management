"""Geração de gráficos científicos a partir dos CSVs em dados/.
Os gráficos são exportados em PDF vetorial e PNG (300 dpi).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D

P = Path(__file__).resolve().parent
D = P / "dados"
O = P / "figuras"
O.mkdir(exist_ok=True)
sns.set_theme(
    context="paper",
    style="whitegrid",
    font="DejaVu Sans",
    font_scale=1.2,
    rc={
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.alpha": 0.23,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.titleweight": "bold",
    },
)
M = ["discreto", "continuo", "hibrido"]
ML = ["M1 Discreto", "M2 Contínuo", "M3 Híbrido"]
A = ["Manual", "Mecânico", "Químico", "Robô"]
COLORS = dict(zip(A, ["#0072B2", "#E69F00", "#999999", "#009E73"]))
MCOL = dict(zip(M, ["#0072B2", "#D55E00", "#009E73"]))


def f(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def save(fig, name):
    fig.savefig(O / f"{name}.pdf", bbox_inches="tight", pad_inches=0.08)
    fig.savefig(O / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


def ticks(ax, axis="x"):
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(
        FuncFormatter(lambda v, pos: f(v, 0))
    )


def legend(fig, names, colors, y=0.0, ncol=None):
    fig.legend(
        handles=[Patch(facecolor=colors[n], label=n) for n in names],
        loc="lower center",
        bbox_to_anchor=(0.5, y),
        ncol=ncol or len(names),
        frameon=False,
    )


# Hierarquia com os dois conjuntos de alternativas; as conexões não sugerem subordinação entre critérios.
fig, ax = plt.subplots(figsize=(8.9, 3.6))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def node(x, y, w, h, txt, fc="#F4F7FA", fs=9):
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=.012",
            linewidth=0.9,
            edgecolor="#6A7B89",
            facecolor=fc,
        )
    )
    ax.text(x, y, txt, ha="center", va="center", fontsize=fs)


def link(x1, y1, x2, y2):
    ax.plot([x1, x2], [y1, y2], color="#89959E", lw=0.9, zorder=0)


node(0.5, 0.90, 0.40, 0.11, "Selecionar tecnologia de manejo", "#E5EEF6", 10)
xs = [0.13, 0.375, 0.625, 0.865]
for x, t in zip(
    xs, ["C1 • Custo", "C2 • Capacidade", "C3 • Controle e dano", "C4 • Recursos"]
):
    link(0.5, 0.845, x, 0.70)
    node(x, 0.65, 0.226, 0.10, t, "#EAF2F4", 9)
for x, t in zip(
    xs,
    [
        "R$/ha",
        "ha/h",
        "Eficácia (%)\nDano (%)",
        "Energia (MJ/ha)\nHerbicida* (kg i.a./ha)",
    ],
):
    link(x, 0.60, x, 0.49)
    node(x, 0.42, 0.226, 0.14, t, fs=9)
for x, txt in [
    (0.26, "Principal\nManual · Mecânico · Robô"),
    (0.74, "Ampliado\nManual · Mecânico · Químico · Robô"),
]:
    node(x, 0.18, 0.44, 0.14, txt, "#E8F3ED", 9)
ax.text(
    0.5,
    0.035,
    "* Herbicida integra C4 apenas no cenário ampliado.",
    ha="center",
    fontsize=9,
    color="#555",
)
save(fig, "hierarquia")
# Determinístico
r = pd.read_csv(D / "ranking.csv")
r = r[(r.perfil == "Grupo") & r.sem_trabalho & ~r.sem_recursos].copy()
r["pct"] = r.prioridade * 100
fig, axes = plt.subplots(1, 2, figsize=(9.1, 3.9), sharey=True)
for ax, sc, title in zip(
    axes, ["principal", "ampliado"], ["(a) Cenário principal", "(b) Cenário ampliado"]
):
    q = r[r.cenario == sc]
    al = [x for x in A if x in q.alternativa.values]
    sns.barplot(
        data=q,
        x="alternativa",
        y="pct",
        hue="metodo",
        order=al,
        hue_order=M,
        palette=MCOL,
        ax=ax,
        errorbar=None,
    )
    for c in ax.containers:
        ax.bar_label(c, labels=[f(v, 1) for v in c.datavalues], fontsize=8, padding=2)
    ax.set(
        title=title,
        xlabel="",
        ylabel="Prioridade (%)" if sc == "principal" else "",
        ylim=(0, 48),
    )
    ax.legend_.remove()
    ticks(ax, "y")
legend(fig, ML, dict(zip(ML, [MCOL[m] for m in M])), y=0.005)
fig.tight_layout(rect=[0, 0.085, 1, 1])
save(fig, "ranking_deterministico")
# Frequências por cenário e filtro
fr = pd.read_csv(D / "frequencias.csv")
for sc, title in [("principal", "Principal"), ("ampliado", "Ampliado")]:
    al = [x for x in A if sc == "ampliado" or x != "Químico"]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.25), sharex=True, sharey=True)
    for ax, fil in zip(axes, [False, True]):
        q = (
            fr[(fr.cenario == sc) & (fr.filtro80_10 == fil)]
            .set_index(["metodo", "lider"])
            .frequencia.reindex(
                pd.MultiIndex.from_product([M, al], names=["metodo", "lider"]),
                fill_value=0,
            )
            .reset_index()
        )
        q["pct"] = 100 * q.frequencia
        sns.barplot(
            data=q,
            y="metodo",
            x="pct",
            hue="lider",
            order=M,
            hue_order=al,
            palette=COLORS,
            ax=ax,
            errorbar=None,
        )
        ax.set(
            title="(a) Sem filtro" if not fil else "(b) Com filtro 80/10",
            xlabel="Frequência de liderança (%)",
            ylabel="",
            xlim=(0, 115),
        )
        ax.set_yticks(range(3), ML)
        ax.set_xticks([0, 25, 50, 75, 100])
        ticks(ax)
        for c in ax.containers:
            ax.bar_label(
                c, labels=[f(v, 2) for v in c.datavalues], padding=2, fontsize=8
            )
        ax.legend_.remove()
    legend(fig, al, COLORS, y=0.005)
    fig.tight_layout(rect=[0, 0.085, 1, 1])
    save(fig, "lideranca_" + sc)
# Quantis sem filtro (todos os escores comparáveis)
q = pd.read_csv(D / "quantis.csv").rename(columns={"Unnamed: 3": "quantil"})
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.25), sharex=True)
for ax, sc, title in zip(
    axes, ["principal", "ampliado"], ["(a) Principal", "(b) Ampliado"]
):
    al = [x for x in A if sc == "ampliado" or x != "Químico"]
    for mi, m in enumerate(M):
        for ai, alt in enumerate(al):
            z = (
                q[(q.cenario == sc) & ~q.filtro80_10 & (q.metodo == m)].set_index(
                    "quantil"
                )[alt]
                * 100
            )
            y = ai + (mi - 1) * 0.23
            ax.errorbar(
                z.loc[0.5],
                y,
                xerr=[[z.loc[0.5] - z.loc[0.025]], [z.loc[0.975] - z.loc[0.5]]],
                fmt=["o", "s", "D"][mi],
                color=MCOL[m],
                capsize=2,
                markersize=4.5,
                lw=1.7,
            )
    ax.set(
        title=title,
        xlabel="Prioridade (%)",
        yticks=range(len(al)),
        yticklabels=al,
        xlim=(8, 51),
        ylim=(len(al) - 0.5, -0.5),
    )
    ticks(ax)
fig.legend(
    handles=[
        Line2D([0], [0], color=MCOL[m], marker=mk, label=l, lw=1.7)
        for m, mk, l in zip(M, ["o", "s", "D"], ML)
    ],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.005),
    ncol=3,
    frameon=False,
)
fig.tight_layout(rect=[0, 0.085, 1, 1])
save(fig, "quantis_sem_filtro")
# Elegibilidade e convergência: diferentes unidades e denominadores em painéis próprios
elig = pd.read_csv(D / "elegibilidade.csv")
comp = pd.read_csv(D / "comparacao_10k_100k.csv")
fig, axes = plt.subplots(
    1, 2, figsize=(9.4, 3.85), gridspec_kw={"width_ratios": [0.85, 1.15]}
)
ax = axes[0]
sns.barplot(
    data=elig,
    y="alternativa",
    x=elig.frequencia * 100,
    hue="alternativa",
    order=A,
    hue_order=A,
    palette=COLORS,
    legend=False,
    ax=ax,
    errorbar=None,
)
for c in ax.containers:
    ax.bar_label(c, labels=[f(v, 2) + "%" for v in c.datavalues], padding=3, fontsize=9)
ax.set(
    title="(a) Elegibilidade (filtro 80/10)",
    xlabel="Iterações elegíveis (%)",
    ylabel="",
    xlim=(0, 117),
    xticks=[0, 25, 50, 75, 100],
)
ticks(ax)
ax = axes[1]
z = comp.groupby(
    ["cenario", "metodo", "filtro80_10"], as_index=False
).diferenca_pp.max()
z["config"] = (
    z.cenario.map({"principal": "Principal", "ampliado": "Ampliado"})
    + " / "
    + z.metodo.map(dict(zip(M, ["M1", "M2", "M3"])))
)
z["filtro"] = z.filtro80_10.map({False: "Sem filtro", True: "Com filtro"})
order = [sc + " / " + m for sc in ["Principal", "Ampliado"] for m in ["M1", "M2", "M3"]]
sns.barplot(
    data=z,
    y="config",
    x="diferenca_pp",
    hue="filtro",
    order=order,
    hue_order=["Sem filtro", "Com filtro"],
    palette=["#0072B2", "#D55E00"],
    ax=ax,
    errorbar=None,
)
for c in ax.containers:
    ax.bar_label(c, labels=[f(v, 3) for v in c.datavalues], padding=2, fontsize=7.2)
ax.set(
    title="(b) Diferença máxima entre 10k e 100k",
    xlabel="Diferença absoluta (p.p.)",
    ylabel="",
    xlim=(0, 1.02),
    xticks=[0, 0.25, 0.5, 0.75, 1],
)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f(v, 2)))
ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.22),
    ncol=2,
    fontsize=8,
    frameon=False,
    title=None,
)
fig.tight_layout(rect=[0, 0.085, 1, 1])
save(fig, "elegibilidade_estabilidade")
# Análise econômica ilustrativa
fig, ax = plt.subplots(figsize=(5, 3.1))
x = np.linspace(0, 10, 201)
delta = 450 - (225 + 5000 / 300 + 2.25 * 0.95 + 0.5) - 36 * x
ax.plot(x, delta, color="#0072B2", lw=2)
ax.axhline(0, color="#777", lw=1)
t = (450 - (225 + 5000 / 300 + 2.25 * 0.95 + 0.5)) / 36
ax.scatter([t], [0], color="#D55E00", zorder=3)
ax.annotate(
    "Equilíbrio: " + f(t, 2) + " p.p.",
    xy=(t, 0),
    xytext=(2.6, -108),
    arrowprops={"arrowstyle": "->", "color": "#666"},
    fontsize=9,
)
ax.set(
    xlabel="Perda adicional de produtividade do robô (p.p.)",
    ylabel="Vantagem do robô (R$/ha)",
    xlim=(0, 10),
    ylim=(-180, 235),
)
fig.tight_layout()
save(fig, "limiar_economico")

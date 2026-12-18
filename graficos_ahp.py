"""Gráficos do artigo com os mesmos julgamentos, entradas e sorteios de M2."""
import json
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from modelo import J, X, amostrar
from robustez import pesos_m2
from sintese_ahp import calcular, criterios, ids, utilidades

ROOT = Path(__file__).resolve().parent
DADOS = ROOT / "dados"
FIGURAS = ROOT / "figuras"
FIGURAS_ARTIGO = ROOT / "podes" / "figuras"
NOMES = ["Manual", "Mecânico", "Robô"]
CORES = ["#0068A6", "#CB570D", "#00846D"]
TINTA = "#193349"


def margens():
    # A1, A2 e A4 passam em 80/10. Só A4 sai em 85/10.
    rng = np.random.default_rng(42)
    recorte = []
    for _ in range(100_000):
        x, j = amostrar(rng)
        if (80 <= x[3, 3] < 85 and min(x[0, 3], x[1, 3]) >= 85
                and max(x[0, 4], x[1, 4], x[3, 4]) <= 10):
            recorte.append((x, j))
    x, j = map(np.asarray, zip(*recorte))
    u, g = utilidades(x), pesos_m2(j)
    referencia = pd.read_csv(DADOS / "pares_cruzamento.csv").set_index("regra")
    res = {}
    for nome, modo in [("AIJ_D", "soma"), ("AIJ_I", "maximo")]:
        dados = []
        for corte in (80, 85):
            mask = x[:, [0, 1, 3], 3] >= corte
            p = calcular(u, mask, g, modo)
            p /= p.sum(axis=1, keepdims=True)
            dados.append(100 * (p[:, 0] - p[:, 1]))
        a, b = dados
        ref = referencia.loc[nome]
        assert len(a) == ref.n and (a * b != 0).all()
        assert ((a < 0) & (b > 0)).sum() == ref.A2_A1
        assert ((a > 0) & (b < 0)).sum() == ref.A1_A2
        res[nome] = np.column_stack(dados)
    return res

def porcentagem(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",") + "%"


def milhar(x):
    return f"{x:,}".replace(",", ".")


def salvar(fig, nome):
    for extensao, pasta in (("pdf", FIGURAS_ARTIGO), ("png", FIGURAS)):
        fig.savefig(pasta / f"{nome}.{extensao}", bbox_inches="tight",
                    pad_inches=0.055, dpi=300)
    plt.close(fig)


def faixas(base, taxa, minimo=0.1, maximo=0.9):
    """Interseções das retas de prioridade que alteram a primeira posição."""
    limites = [minimo, maximo]
    for i, j in combinations(range(len(base)), 2):
        if taxa[i] != taxa[j]:
            q = (base[j] - base[i]) / (taxa[i] - taxa[j])
            if minimo < q < maximo:
                limites.append(q)
    cortes = sorted(set(limites))
    intervalos = []
    for a, b in zip(cortes, cortes[1:]):
        lider = np.argmax(base + taxa * (a + b) / 2)
        if intervalos and intervalos[-1][2] == lider:
            a = intervalos.pop()[0]
        intervalos.append((a, b, lider))
    return intervalos


def escores_trabalho(modo):
    """Escores antes da normalização final, afins no peso local do trabalho."""
    _, g, _ = criterios(J)
    u = utilidades(X[None, :, :])[0]
    trabalho = 1 / X[ids, 2]
    normalizar = {"soma": np.sum, "maximo": np.max}[modo]
    locais = u / normalizar(u, axis=0)
    base = locais @ g
    taxa = g[1] * (trabalho / normalizar(trabalho) - locais[:, 1])
    peso = 1 / (1 + np.exp(np.log(J[:, 6]).mean()))
    return base, taxa, peso


def painel_faixas(ax, linhas, peso, titulo, inicio, fim):
    n = len(linhas)
    ax.set(xlim=(inicio, fim), ylim=(-.72, n + .07), yticks=[])
    ax.set_xticks(range(inicio, fim + 1, 10))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=2)
    ax.grid(axis="x", color="#d6e0e8", linewidth=.55)
    ax.set_axisbelow(True)
    ax.set_title(titulo, loc="left", x=-.27, weight="bold", fontsize=10, pad=5)
    trans = ax.get_yaxis_transform()
    ax.text(-.27, n-.25, "Filtro", transform=trans, weight="bold")
    ax.text(-.17, n-.25, "Síntese", transform=trans, weight="bold")
    ax.text(peso*100, n-.25, "Grupo  " + porcentagem(peso*100), weight="bold", ha="center")
    ax.axvline(peso*100, ymax=1-.47/(n+.79), color=TINTA, lw=1, ls=(0, (3, 2)), zorder=1)
    for y, (corte, modo, resultado) in zip(reversed(range(n)), linhas):
        ax.text(-.27, y, f"{corte}/10", transform=trans, va="center")
        ax.text(-.17, y, "Distributiva" if modo == "soma" else "Ideal",
                transform=trans, va="center")
        for a, b, i in resultado:
            ax.barh(y, (b-a)*100, left=a*100, color=CORES[i], height=.51,
                    edgecolor="white", lw=.7, zorder=2)
            ax.text((a+b)*50, y, NOMES[i], color="white", fontsize=8.5,
                    ha="center", va="center", weight="bold", zorder=3)
            if a > inicio/100:
                ax.text(a*100, y-.3, porcentagem(a*100), va="top", ha="center",
                        fontsize=8, bbox=dict(fc="white", ec="none", pad=.1))
        ax.scatter(peso*100, y+.27, marker="v", s=36, facecolor=TINTA,
                   edgecolor="white", lw=.6, zorder=4)


def lideranca_por_peso():
    painel = json.loads((DADOS / "ahp_painel.json").read_text())
    q = painel["q"]
    limites = pd.read_csv(DADOS / "ahp_limites_Q08.csv").query("regra == 2")
    fixos = pd.read_csv(DADOS / "ahp_fixos.csv").query("regra == 2")
    fig, eixos = plt.subplots(2, 1, figsize=(7.35, 4.16),
                             gridspec_kw={"height_ratios": [4.79, 2.79], "hspace": .5})
    controle = []
    for corte, modo in [(80, "soma"), (80, "maximo"), (85, "soma"), (85, "maximo")]:
        base, taxa = np.asarray(painel[modo + str(corte)])
        resultado = faixas(base, taxa)
        for limiar, _, _ in resultado[1:]:
            topo = np.sort(base + limiar * taxa)
            np.testing.assert_allclose(topo[-1], topo[-2], atol=1e-12, rtol=0)
        if modo == "soma":
            ref = limites[limites.corte == corte]
            np.testing.assert_allclose([[a, b] for a, b, _ in resultado],
                                       ref[["controle_de", "controle_ate"]], atol=1e-12, rtol=0)
            assert [NOMES[i] for _, _, i in resultado] == ref.lider_interior.tolist()
        variante = "AIJ" if modo == "soma" else "ideal_relativo"
        linha = fixos[(fixos.corte == corte) & (fixos.variante == variante)].iloc[0]
        p = base + q * taxa
        np.testing.assert_allclose(p / p.sum(), linha[NOMES].fillna(0).to_numpy(float))
        print(corte, modo, [(porcentagem(100*a), NOMES[i]) for a, b, i in resultado])
        controle.append((corte, modo, resultado))
    painel_faixas(eixos[0], controle, q, "(a) Peso do controle no desempenho agronômico (%)", 10, 90)

    fixos_m2 = pd.read_csv(DADOS / "m2_fixos.csv").set_index(["teste", "modo"])
    trabalho = []
    for modo, sigla in [("soma", "D"), ("maximo", "I")]:
        base, taxa, peso = escores_trabalho(modo)
        for teste, t in [("referencia", 0), ("Q07", peso)]:
            p = base + t * taxa
            ref = fixos_m2.loc[(teste, sigla), ["manual80", "trator80", "robo80"]]
            np.testing.assert_allclose(100*p/p.sum(), ref.to_numpy(float), atol=1e-10, rtol=0)
        resultado = faixas(base, taxa, 0, 1)
        for limiar, _, _ in resultado[1:]:
            topo = np.sort(base + limiar * taxa)
            np.testing.assert_allclose(topo[-1], topo[-2], atol=1e-12, rtol=0)
            print("Trabalho", modo, porcentagem(100*limiar), "grupo", porcentagem(100*peso))
        trabalho.append((80, modo, resultado))
    painel_faixas(eixos[1], trabalho, peso, "(b) Peso do trabalho humano na operação (%)", 0, 100)
    salvar(fig, "lideranca_q08")


def inversoes(dados):
    fig, eixos = plt.subplots(1, 2, figsize=(7.55, 3.12), sharex=True, sharey=True,
                              gridspec_kw={"wspace": .13})
    for ax, nome, titulo in zip(eixos, ["AIJ_D", "AIJ_I"], ["(a) Distributiva", "(b) Ideal"]):
        x, y = dados[nome].T
        mudou = x * y < 0
        ax.set(xlim=(-16, 16), ylim=(-16, 18), xticks=range(-15, 16, 5),
               yticks=range(-15, 16, 5))
        ax.set_title(titulo, weight="bold", pad=6, fontsize=10)
        ax.fill_between([-16, 0], 0, 18, fc="#fff2e5")
        ax.fill_between([0, 16], -16, 0, fc="#fff2e5")
        ax.axhline(0, lw=.7, color="#4d6171")
        ax.axvline(0, lw=.7, color="#4d6171")
        ax.set_axisbelow(True)
        ax.grid(lw=.35, color="#dae1e6")
        ax.tick_params(length=0, pad=3, labelsize=8.5)
        ax.spines[:].set_visible(False)
        for selecao, cor in [(~mudou, "#00588a"), (mudou, "#bc4500")]:
            ax.scatter(x[selecao], y[selecao], s=1.8, c=cor, alpha=.24,
                       linewidths=0, zorder=3)
        for ix, iy, rotulo, sinal in [(-15, 16.8, "Mecânico → Manual", 1),
                                      (15, -14.9, "Manual → Mecânico", -1)]:
            n = ((x*sinal < 0) & (y*sinal > 0)).sum()
            linhas = [rotulo, milhar(n)+"  ·  "+porcentagem(n*100/len(x))]
            for k, txt in enumerate(linhas):
                ax.text(ix, iy-k*sinal*2.4, txt, fontsize=8.25,
                        weight="bold" if k else "normal", color="#923700",
                        ha="left" if sinal == 1 else "right",
                        va="top" if sinal == 1 else "bottom", zorder=4)
        if nome == "AIJ_I":
            # Detalhe do quadrante inferior direito, na mesma unidade dos eixos.
            raras = (x > 0) & (y < 0)
            assert (x[raras] < .24).all() and (y[raras] > -.24).all()
            zoom = ax.inset_axes([.685, .229, .235, .175])
            zoom.scatter(x[raras], y[raras], s=8, color="#b44400", lw=.3, ec="white")
            zoom.set(xlim=(0, .25), ylim=(-.25, 0))
            zoom.set_xticks([0, .25], ["0", "0,25"])
            zoom.set_yticks([-.25, 0], ["−0,25", "0"])
            zoom.tick_params(length=2, pad=1.5, labelsize=7)
            for borda in zoom.spines.values():
                borda.set_color("#ad744f")
                borda.set_linewidth(.7)
            ax.annotate("", xy=(.3, -.4), xytext=(5.65, -3.9),
                        arrowprops=dict(arrowstyle="->", lw=.7, color="#923700"))
        ax.set_xlabel("Margem em 80/10 (p.p.)")
    eixos[0].set_ylabel("Margem em 85/10 (p.p.)")
    salvar(fig, "margens_pareadas")


def lideranca_por_conjunto():
    trans = pd.read_csv(DADOS / "transicoes_m2.csv")
    rotulos = ["Só manual", "Manual e mecânico", "Manual e robô", "Os três manejos"]
    tabela = trans.pivot_table(index="elegiveis", columns="depois", values="n",
                              aggfunc="sum", fill_value=0)
    tabela = tabela.loc[["A1", "A1+A2", "A1+A4", "A1+A2+A4"], NOMES]
    tabela.loc["total"] = tabela.sum()
    ref = pd.read_csv(DADOS / "lideranca_condicional.csv").query(
        "metodo == 'continuo' and regra == 'recalculado'").set_index("recorte")
    for rotulo, linhas in [("total", [4]), ("uma", [0]), ("duas", [1, 2]), ("tres", [3])]:
        np.testing.assert_array_equal(tabela.iloc[linhas].sum(), ref.loc[rotulo, NOMES])
    fig, ax = plt.subplots(figsize=(7.5, 2.12))
    ax.set(xlim=(0, 100), ylim=(-.55, 5.05))
    ax.set_axis_off()
    for x, label in [(-46, "Manejos elegíveis"), (-4, "Sorteios")]:
        ax.text(x, 4.83, label, ha="left" if x < -4 else "right", va="center", weight="bold")
    for i, (nome, cor) in enumerate(zip(NOMES, CORES)):
        pos = [1, 31, 67][i]
        ax.scatter(pos, 4.83, c=cor, s=48, marker="s")
        ax.text(pos+2.7, 4.83, nome, va="center", weight="bold")
    for y, rotulo, vetor in zip([4, 3.1, 2.2, 1.3, .1], rotulos+["Total"], tabela.values):
        n = vetor.sum()
        estilo = dict(weight="bold" if rotulo == "Total" else "normal", va="center")
        ax.text(-46, y, rotulo, **estilo)
        ax.text(-4, y, milhar(n), ha="right", **estilo)
        esquerda = 0
        for contagem, cor in zip(vetor, CORES):
            pct = 100 * contagem / n
            if contagem:
                ax.barh(y, pct, left=esquerda, height=.66, fc=cor, ec="white", lw=.6)
                fora = pct < 9
                ax.text(101 if fora else esquerda+pct/2, y, porcentagem(pct, 2),
                        color=cor if fora else "white", va="center",
                        ha="left" if fora else "center", weight="bold", fontsize=8.5)
                esquerda += pct
    ax.plot([-46, 100], [.7, .7], color="#aabbc8", lw=.7, clip_on=False)
    salvar(fig, "lideranca_elegiveis")


def gerar(dados):
    FIGURAS.mkdir(exist_ok=True)
    FIGURAS_ARTIGO.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 9,
                         "pdf.fonttype": 42, "text.color": TINTA, "axes.labelcolor": TINTA,
                         "axes.titlecolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA}):
        lideranca_por_peso()
        inversoes(dados)
        lideranca_por_conjunto()


if __name__ == "__main__":
    gerar(margens())

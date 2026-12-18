import numpy as np
import pandas as pd
import itertools
import argparse
from pathlib import Path

P = Path(__file__).parent
# Q01–Q09 transcritos das três planilhas coincidentes; valores orientados esquerda/direita
# Linhas na ordem dos formulários: João, Henrique e Luiz.
J = np.array(
    [
        [1, 1 / 3, 3, 1 / 3, 3, 9, 5, 3, 1 / 3],
        [1 / 3, 1 / 2, 2, 2, 5, 4, 1 / 3, 3, 1 / 3],
        [1, 1 / 5, 2, 1 / 5, 2, 9, 3, 1 / 3, 1 / 5],
    ]
)


def mat(v, n):
    a = np.ones((n, n))
    for (i, j), x in zip(itertools.combinations(range(n), 2), v):
        a[i, j] = x
        a[j, i] = 1 / x
    return a


def eig(a):
    v, u = np.linalg.eig(a)
    i = v.real.argmax()
    w = abs(u[:, i].real)
    n = len(a)
    return w / w.sum(), (
        max(0, (v[i].real - n) / (n - 1) / {3: 0.58, 4: 0.9}[n]) if n > 2 else np.nan
    )


PASSADAS_POR_LINHA = 2
HORAS_LIMPEZA = 12  # Total por hectare físico, já inclui as duas passadas.
CONTROLE_ROBO = 80  # Estimativa de campo do autor após a limpeza completa.


AREA_HA = 6
SAFRAS_ANO = 2
LIMPEZAS_SAFRA = 1  # Rateio informado para a área integral.
VIDA_ANOS = 2  # Estimativa local com manutenção preventiva a cada safra.
HA_ANO = AREA_HA * SAFRAS_ANO * LIMPEZAS_SAFRA
VIDA_HA = VIDA_ANOS * HA_ANO
MANUTENCAO_SAFRA = 100  # Reais, estimativa local por safra.
AUTONOMIA_H = 8  # Relato do produtor para uma bateria por vez.
KWH_NOMINAIS = 12 * 9 / 1000  # Pioneiro MBR 9A-YS, capacidade C10.
RENDIMENTO_RECARGA = 0.80  # Hipótese ilustrativa, sem medição na tomada.


def operacao_robo(horas=HORAS_LIMPEZA, vida=VIDA_HA, manutencao_safra=MANUTENCAO_SAFRA):
    """Custo, capacidade, supervisão e energia por hectare físico concluído."""
    manutencao = manutencao_safra / (AREA_HA * LIMPEZAS_SAFRA)
    energia = KWH_NOMINAIS / RENDIMENTO_RECARGA * 3.6 * horas / AUTONOMIA_H
    custo = horas * 18.75 + 5000 / vida + energia / 3.6 * 0.95 + manutencao
    return custo, 1 / horas, horas, energia


# Custo, capacidade, trabalho, eficácia, dano, energia, herbicida.
custo, capacidade, trabalho, energia = operacao_robo()
X = np.array(
    [
        [450, 1 / 8, 24, 90, 4, 0, 0],
        [450, 1 / 3, 8, 90, 10, 720, 0],
        [189.09, 1, 2, 90, 3, 216, 1.2],
        [custo, capacidade, trabalho, CONTROLE_ROBO, 3, energia, 0],
    ]
)
N = np.array(["Manual", "Mecânico", "Químico", "Robô"])
K = np.array(
    ["Custo", "Capacidade", "Trabalho", "Eficácia", "Dano", "Energia", "Herbicida"]
)
# químico: insumo 49,09 + 100 máquina + 40 trabalho; massa 1,2 aproximada, não prescrição


def amostrar(rng):
    """Uma realização compartilhada pelos cenários, métodos e filtros."""
    x = X.copy()
    # Preserva o fluxo aleatório original. O quarto custo é calculado abaixo.
    x[:3, 0] *= rng.triangular(0.8, 1, 1.3, 4)[:3]
    x[:, 3] = rng.triangular([80, 80, 75, 60], X[:, 3], [98, 98, 98, 90])
    x[:, 4] = rng.triangular([1, 3, 1, 1], X[:, 4], [8, 15, 8, 10])
    x[3, [0, 1, 2, 5]] = operacao_robo(
        rng.triangular(8, HORAS_LIMPEZA, 18),
        HA_ANO * rng.triangular(1, VIDA_ANOS, 3),
        MANUTENCAO_SAFRA * rng.triangular(0.8, 1, 1.3),
    )
    j = J * np.exp(rng.normal(0, 0.15, J.shape))
    return x, np.clip(j, 1 / 9, 9)


def run(
    x,
    scenario,
    method,
    judges=J,
    dropwork=True,
    dropenergy=False,
    k=36,
    filtering=False,
    threshold=80,
    damage=10,
    report=None,
    contributions=None,
):
    ids = np.array([0, 1, 3] if scenario == "principal" else [0, 1, 2, 3])
    if filtering:
        ids = ids[(x[ids, 3] >= threshold) & (x[ids, 4] <= damage)]
    if not len(ids):
        return ids, np.array([])
    j = np.exp(np.log(judges).mean(axis=0))
    c = mat(j[:6], 4)
    active = [0, 1, 2] if dropenergy else [0, 1, 2, 3]
    c = c[np.ix_(active, active)]
    w, rc = eig(c)
    cw = dict(zip(active, w))
    g = np.zeros(7)
    g[0] = cw[0]
    g[1:3] = cw[1] * eig(mat(j[6:7], 2))[0]
    g[3:5] = cw[2] * eig(mat(j[7:8], 2))[0]
    if dropwork:
        g[1] += g[2]
        g[2] = 0
    if not dropenergy:
        g[5:7] = (
            cw[3] * eig(mat(j[8:9], 2))[0] if scenario != "principal" else [cw[3], 0]
        )
    if report is not None:
        report.append(("criterios", len(c), rc))
        for q in [6, 7, 8]:
            if (q == 6 and dropwork) or (
                q == 8 and (dropenergy or scenario == "principal")
            ):
                continue
            report.append((f"Q{q+1:02}", 2, np.nan))
    out = np.zeros(len(ids))
    for h in np.flatnonzero(g):
        z = x[ids, h]
        if method != "hibrido" and h == 4 and np.any(z <= 0):
            raise ValueError("Dano deve ser positivo para a transformação inversa.")
        u = z if method == "hibrido" else (
            z
            if h in [1, 3]
            else (1 / (1 + z / k) if h == 5 else 1 / (1 + z / 0.5) if h == 6 else 1 / z)
        )
        if method == "discreto":
            if h in [5, 6]:
                _, r = np.unique(z, return_inverse=True)
                u = 9 ** (-r / max(1, r.max()))
            a = np.ones((len(z), len(z)))
            alpha = (
                min(1, np.log(9) / np.log(u.max() / u.min()))
                if u.max() > u.min()
                else 1
            )
            for i, jj in itertools.combinations(range(len(z)), 2):
                r = u[i] / u[jj]
                v = (
                    1
                    if r == 1
                    else min(9, max(2, int(np.floor(max(r, 1 / r) ** alpha + 0.5))))
                )
                a[i, jj] = v if r >= 1 else 1 / v
                a[jj, i] = 1 / a[i, jj]
            if len(z) > 1:
                l, rr = eig(a)
            else:
                l, rr = np.ones(1), np.nan
        elif method == "continuo":
            l, rr = eig(u[:, None] / u[None, :]) if len(u) > 1 else (np.ones(1), np.nan)
        else:
            # utilidade linear min-max; epsilon evita zero absoluto; pesos AHP mantidos
            y = z if h in [1, 3] else -z
            l = (
                np.ones(len(z))
                if np.ptp(y) == 0
                else 0.1 + 0.9 * (y - y.min()) / np.ptp(y)
            )
            l = l / l.sum()
            rr = np.nan
        out += g[h] * l
        if contributions is not None:
            contributions[K[h]] = g[h] * l
        if report is not None:
            report.append((K[h], len(ids), rr))
    return ids, out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=10000)
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--output", default="resultados")
    args = a.parse_args()
    p = Path(args.output)
    p.mkdir(exist_ok=True)
    rows = []
    cr = []
    for sc, me, work, energy in itertools.product(
        ["principal", "ampliado"],
        ["discreto", "continuo", "hibrido"],
        [True, False],
        [True, False],
    ):
        for name, j in [
            ("Grupo", J),
            ("João", J[:1]),
            ("Henrique", J[1:2]),
            ("Luiz", J[2:]),
            ("Sem João", J[1:]),
            ("Sem Henrique", J[[0, 2]]),
            ("Sem Luiz", J[:2]),
        ]:
            r = []
            ids, v = run(X, sc, me, j, work, energy, report=r)
            rows.extend((sc, me, work, energy, name, N[i], s) for i, s in zip(ids, v))
            cr.extend((sc, me, work, energy, name, *z) for z in r)
    pd.DataFrame(
        rows,
        columns=[
            "cenario",
            "metodo",
            "sem_trabalho",
            "sem_recursos",
            "perfil",
            "alternativa",
            "prioridade",
        ],
    ).to_csv(p / "ranking.csv", index=False)
    pd.DataFrame(
        cr,
        columns=[
            "cenario",
            "metodo",
            "sem_trabalho",
            "sem_recursos",
            "perfil",
            "matriz",
            "ordem",
            "RC",
        ],
    ).to_csv(p / "consistencia.csv", index=False)
    # intervalos exploratórios, não distribuições calibradas. custo do robô derivado de tempo, vida, energia e manutenção
    rng = np.random.default_rng(args.seed)
    records = []
    for it in range(args.n):
        x, j = amostrar(rng)
        for sc, me, fil in itertools.product(
            ["principal", "ampliado"],
            ["discreto", "continuo", "hibrido"],
            [False, True],
        ):
            ids, v = run(x, sc, me, j, True, False, filtering=fil)
            win = N[ids[np.argmax(v)]] if len(ids) else "Nenhuma"
            records.append(
                (
                    it,
                    sc,
                    me,
                    fil,
                    win,
                    *[v[list(ids).index(i)] if i in ids else np.nan for i in range(4)],
                )
            )
    d = pd.DataFrame(
        records, columns=["iteracao", "cenario", "metodo", "filtro80_10", "lider", *N]
    )
    d.to_csv(p / "monte_carlo.csv", index=False)
    d.groupby(["cenario", "metodo", "filtro80_10", "lider"]).size().div(args.n).rename(
        "frequencia"
    ).to_csv(p / "frequencias.csv")
    d.groupby(["cenario", "metodo", "filtro80_10"])[list(N)].quantile(
        [0.025, 0.5, 0.975]
    ).to_csv(p / "quantis.csv")


if __name__ == "__main__":
    main()

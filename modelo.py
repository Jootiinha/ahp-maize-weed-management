import numpy as np
import pandas as pd
import itertools
import argparse
from pathlib import Path

P = Path(__file__).parent
# Q01–Q09 transcritos das três planilhas coincidentes; valores orientados esquerda/direita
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


# custo, capacidade, trabalho, eficácia, dano, energia, herbicida; dados provisórios
X = np.array(
    [
        [450, 1 / 8, 24, 90, 4, 0, 0],
        [450, 1 / 3, 8, 90, 10, 720, 0],
        [189.09, 1, 2, 90, 3, 216, 1.2],
        [245.02, 1 / 12, 12, 75, 3, 8.1, 0],
    ]
)
N = np.array(["Manual", "Mecânico", "Químico", "Robô"])
K = np.array(
    ["Custo", "Capacidade", "Trabalho", "Eficácia", "Dano", "Energia", "Herbicida"]
)
# químico: insumo 49,09 + 100 máquina + 40 trabalho; massa 1,2 aproximada, não prescrição
# robô: 225 trabalho + 16,67 depreciação + 2,1375 energia + 0,50 manutenção =244,30
X[3, 0] = 225 + 5000 / 300 + 2.25 * 0.95 + 0.5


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
        u = (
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
            ("Joao", J[:1]),
            ("Henrique", J[1:2]),
            ("Luiz", J[2:]),
            ("Sem Joao", J[1:]),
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
        x = X.copy()
        x[:, 0] *= rng.triangular(0.8, 1, 1.3, 4)
        x[:, 3] = rng.triangular([80, 80, 75, 60], X[:, 3], [98, 98, 98, 90])
        x[:, 4] = rng.triangular([1, 3, 1, 1], X[:, 4], [8, 15, 8, 10])
        t = rng.triangular(8, 12, 18)
        life = rng.triangular(100, 300, 500)
        x[3, 1] = 1 / t
        x[3, 2] = t
        x[3, 5] = 5.4 * t / 8
        x[3, 0] = (
            t * 18.75 + 5000 / life + x[3, 5] / 3.6 * 0.95 + rng.triangular(0.5, 2, 15)
        )
        j = J * np.exp(rng.normal(0, 0.15, J.shape))
        j = np.clip(j, 1 / 9, 9)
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

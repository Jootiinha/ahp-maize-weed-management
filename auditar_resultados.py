"""Confere os CSVs da simulação e gera resumos reprodutíveis.
Uso: python auditar_resultados.py /caminho/monte_carlo.csv /caminho/monte_carlo_10000.csv
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument("mc100k")
p.add_argument("mc10k")
p.add_argument("--saida", default=str(Path(__file__).parent / "dados"))
args = p.parse_args()
out = Path(args.saida)
out.mkdir(parents=True, exist_ok=True)
a = pd.read_csv(args.mc100k)
b = pd.read_csv(args.mc10k)
keys = ["cenario", "metodo", "filtro80_10"]
alts = ["Manual", "Mecânico", "Químico", "Robô"]
assert a.shape[0] == 1200000 and b.shape[0] == 120000
assert a.iteracao.nunique() == 100000 and b.iteracao.nunique() == 10000
assert a.iloc[: len(b)].equals(b), "As execuções não têm prefixo idêntico"
assert not a.duplicated(["iteracao", *keys]).any()
vazias = a[alts].isna().all(axis=1)
assert vazias.eq(a.lider.eq("Nenhuma")).all()
assert np.allclose(a[alts].sum(axis=1), (~vazias).astype(int))
assert (
    a[alts].eq(a[alts].max(axis=1), axis=0).sum(axis=1) == (~vazias).astype(int)
).all(), "Empate exato nos escores"
assert a.loc[~vazias, alts].idxmax(axis=1).eq(a.lider[~vazias]).all()
for d, n, s in [(a, 100000, ""), (b, 10000, "_10000")]:
    d.groupby(keys + ["lider"]).size().div(n).rename("frequencia").to_csv(
        out / f"frequencias{s}.csv"
    )
    d.groupby(keys)[alts].quantile([0.025, 0.5, 0.975]).to_csv(out / f"quantis{s}.csv")
    assert (d.groupby(keys).size() == n).all()
e = a[(a.cenario == "ampliado") & (a.metodo == "continuo") & a.filtro80_10]
e[alts].notna().mean().rename("frequencia").rename_axis("alternativa").to_csv(
    out / "elegibilidade.csv"
)
f = (
    pd.read_csv(out / "frequencias.csv")
    .merge(
        pd.read_csv(out / "frequencias_10000.csv"),
        on=keys + ["lider"],
        how="outer",
        suffixes=("_100k", "_10k"),
    )
    .fillna(0)
)
f["diferenca_pp"] = 100 * (f.frequencia_100k - f.frequencia_10k).abs()
f.to_csv(out / "comparacao_10k_100k.csv", index=False)

# Mesma iteração e mesmo conjunto elegível, com e sem recálculo das notas.
opcoes = ["Manual", "Mecânico", "Robô"]
linhas = []
for metodo, grupo in a[a.cenario == "principal"].groupby("metodo"):
    com = grupo[grupo.filtro80_10].set_index("iteracao")
    sem = grupo[~grupo.filtro80_10].set_index("iteracao")
    mask = com[opcoes].notna()
    quantidade = mask.sum(axis=1)
    preservado = sem[opcoes].where(mask).fillna(-1).idxmax(axis=1)
    preservado = preservado.where(quantidade > 0, "Nenhuma")
    for recorte, selecao in {
        "total": quantidade >= 0,
        "sem_opcao": quantidade == 0,
        "uma": quantidade == 1,
        "duas": quantidade == 2,
        "duas_ou_mais": quantidade >= 2,
        "tres": quantidade == 3,
        "robo_elegivel": mask["Robô"],
    }.items():
        for regra, lider in [("recalculado", com.lider), ("preservado", preservado)]:
            contagens = lider[selecao].value_counts()
            linhas.append({
                "metodo": metodo, "recorte": recorte, "regra": regra,
                "n": selecao.sum(),
                **{k: contagens.get(k, 0) for k in [*opcoes, "Nenhuma"]},
                "trocas": (preservado[selecao] != com.lider[selecao]).sum(),
            })
pd.DataFrame(linhas).to_csv(out / "lideranca_condicional.csv", index=False)
print("Validação concluída; diferença máxima (p.p.):", f.diferenca_pp.max())

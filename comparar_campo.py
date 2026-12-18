"""Comparação retrospectiva da ficha com C3, sem alterar as entradas do AHP."""
from pathlib import Path

import pandas as pd

from modelo import N, X, run

DADOS = Path(__file__).parent / "dados"
METODOS = ("discreto", "continuo", "hibrido")


def resumir_campo(campo):
    """A unidade é uma linha da ficha, inclusive quando as respostas se repetem."""
    if campo.linha_fonte.duplicated().any() or campo.linha_fonte.isna().any():
        raise ValueError("Cada registro precisa de uma linha de origem distinta.")
    if not campo.mato_restante.isin(["Nenhum", "Pouco", "Muito"]).all():
        raise ValueError("Categoria de mato remanescente não reconhecida.")
    if not campo.milho_machucado.isin(["Sim", "Não"]).all():
        raise ValueError("Dano visível deve estar preenchido com Sim ou Não.")
    pouco = campo.mato_restante.eq("Pouco")
    sem_dano = campo.milho_machucado.eq("Não")
    ficha = campo.assign(pouco=pouco, sem_dano=sem_dano, ambos=pouco & sem_dano)
    return ficha.groupby("manejo", sort=False).agg(
        registros=("linha_fonte", "size"),
        pouco_mato=("pouco", "sum"),
        sem_dano_visivel=("sem_dano", "sum"),
        pouco_e_sem_dano=("ambos", "sum"),
    )


def prioridades_c3():
    """Distribui apenas o peso de C3 entre as opções da referência, sem filtro."""
    tabela = {}
    for metodo in METODOS:
        parcelas = {}
        ids, _ = run(X, "principal", metodo, contributions=parcelas)
        c3 = parcelas["Eficácia"] + parcelas["Dano"]
        tabela["c3_" + metodo + "_pct"] = pd.Series(100 * c3 / c3.sum(), index=N[ids])
    return pd.DataFrame(tabela)


def comparar(campo):
    resumo = resumir_campo(campo)
    c3 = prioridades_c3()
    if set(resumo.index) != set(c3.index):
        raise ValueError("Os manejos observados divergem do cenário principal.")
    return resumo.join(c3, validate="one_to_one")


if __name__ == "__main__":
    fonte = pd.read_csv(DADOS / "observacoes_campo.csv")
    comparar(fonte).to_csv(DADOS / "campo_c3.csv", index_label="manejo")

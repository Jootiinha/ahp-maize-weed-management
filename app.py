"""Interface local do estudo AHP: importação, simulação e revisões independentes do Excel."""

import copy
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from ahp_maize.config import ROOT
from ahp_maize.scenarios import (
    import_workbook,
    decode,
    encode,
    calculate,
    configuration,
    revise,
    save,
    read_saved,
)
from ahp_maize.ranking import rank

st.set_page_config(page_title="AHP · Cenários de manejo", page_icon="🌱", layout="wide")
st.title("Cenários de manejo do milho")
st.caption("Compare tecnologias, examine incertezas e registre suas simulações.")


def open_document(doc):
    for key in list(st.session_state):
        if key.startswith("edit_") or key in {"candidate", "calculation", "active_chart"}:
            del st.session_state[key]
    st.session_state.document = doc
    st.session_state.baseline = copy.deepcopy(doc)


with st.sidebar:
    st.header("Estudo e cenários")
    if "document" not in st.session_state:
        st.info(
            "Importe a planilha uma vez. Depois, reabra os cenários salvos sem precisar do Excel."
        )
    source = ROOT / "Coleta AHP.xlsm"
    if source.exists() and st.button("Importar planilha do projeto", width="stretch"):
        try:
            open_document(import_workbook(source))
            st.rerun()
        except (ValueError, OSError) as exc:
            st.error(str(exc))
    uploaded = st.file_uploader("Importar Excel ou cenário JSON", type=["xlsx", "xlsm", "json"])
    if uploaded and st.button("Abrir arquivo enviado", width="stretch"):
        try:
            if uploaded.name.lower().endswith(".json"):
                doc = decode(uploaded.getvalue().decode("utf-8"))
            else:
                with tempfile.TemporaryDirectory(prefix="ahp-import-") as tmp:
                    path = Path(tmp) / Path(uploaded.name).name
                    path.write_bytes(uploaded.getvalue())
                    doc = import_workbook(path)
            open_document(doc)
            st.rerun()
        except (ValueError, OSError, UnicodeError) as exc:
            st.error(str(exc))
    files = read_saved()
    if files:
        labels = {}
        for path in files:
            try:
                d = json.loads(path.read_text(encoding="utf-8"))
                labels[path.name] = f"{d['name']} · {d['created_utc'][:16]} · {d['id'][:8]}"
            except (ValueError, KeyError):
                labels[path.name] = f"Arquivo inválido: {path.name}"
        selection = st.selectbox(
            "Reabrir cenário salvo", [p.name for p in files], format_func=lambda x: labels[x]
        )
        if st.button("Abrir cenário", width="stretch"):
            try:
                open_document(
                    decode(
                        next(p for p in files if p.name == selection).read_text(encoding="utf-8")
                    )
                )
                st.rerun()
            except (ValueError, OSError) as exc:
                st.error(str(exc))
    st.divider()
    st.caption("Uso local. As alterações ficam na sessão até você salvar ou baixar o cenário.")

if "document" not in st.session_state:
    st.subheader("Comece pela fonte do estudo")
    st.write(
        "Importe os dados na barra lateral. Você poderá alterar os indicadores, os julgamentos e os pesos dos participantes, comparar resultados e salvar versões com o motivo das alterações."
    )
    st.stop()

base = st.session_state.document
config = configuration(base)
st.subheader(base["name"])
a, b, c = st.columns(3)
a.metric("Alternativas", len(config["alternatives"]))
b.metric("Participantes", len(config["participants"]))
c.metric("Origem", base["source"]["filename"])
st.caption(
    f"Versão {base['id'][:8]} · Fonte preservada · Nenhuma edição é escrita na planilha original."
)

simulate_tab, compare_tab, source_tab = st.tabs(
    ["Simular cenário", "Comparar e explorar", "Fontes e histórico"]
)
with simulate_tab:
    person = st.selectbox(
        "Participante cujos julgamentos serão exibidos", config["participants"], key="edit_person"
    )
    index = config["participants"].index(person)
    mode_label = st.radio(
        "Comparações das alternativas",
        ["Recalcular pelos indicadores", "Manter julgamentos registrados"],
        key="edit_mode",
        horizontal=True,
    )
    mode = "computed" if mode_label.startswith("Recalcular") else "recorded"
    with st.form("scenario_form"):
        name = st.text_input("Nome do cenário", value="Nova simulação", key="edit_name")
        st.caption(
            "Ao mudar indicadores, use o recálculo. Os julgamentos registrados continuam preservados no cenário de origem."
        )
        rows = [
            {
                "Indicador": spec["name"],
                "Unidade": spec["unit"],
                **{
                    label: float(base["data"]["performance"][i][j])
                    for j, label in enumerate(config["alternatives"])
                },
            }
            for i, spec in enumerate(config["indicators"])
        ]
        edited = st.data_editor(
            rows,
            disabled=["Indicador", "Unidade"],
            num_rows="fixed",
            hide_index=True,
            key="edit_performance",
            width="stretch",
            column_config={
                label: st.column_config.NumberColumn(min_value=0.0, format="%.4f")
                for label in config["alternatives"]
            },
        )
        st.markdown("**Peso dos participantes**")
        columns = st.columns(len(config["participants"]))
        weights = [
            columns[i].number_input(
                person,
                min_value=0.0,
                value=float(base["weights"][i]),
                step=0.1,
                key=f"edit_weight_{i}",
            )
            for i, person in enumerate(config["participants"])
        ]
        left, right = st.columns(2)
        control = left.number_input(
            "Controle mínimo aceitável (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(config["eligibility"]["min_control"]),
            key="edit_control",
        )
        damage = right.number_input(
            "Dano máximo aceitável (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(config["eligibility"]["max_damage"]),
            key="edit_damage",
        )
        with st.expander("Editar julgamentos individuais"):
            st.caption(
                "No recálculo, apenas Q01–Q09 são editáveis. Q10–Q51 são calculadas pelos indicadores; no modo registrado, todas as questões ficam disponíveis."
            )
            st.caption(
                "Razão A/B: 3 favorece A, 1/3 favorece B. Use apenas a escala de Saaty e seus recíprocos. Edições são hipóteses do cenário, sem atribuição de nova validação ao participante."
            )
            original_records = {
                record["question"]: record
                for record in base["data"].get("judgment_records", [])
                if record["participant"] == config["schema"]["sheets"]["participants"][index]
            }
            qrows = [
                {
                    "Questão": f"Q{i + 1:02d}",
                    "Opção A": original_records.get(f"Q{i + 1:02d}", {}).get("left", "A"),
                    "Opção B": original_records.get(f"Q{i + 1:02d}", {}).get("right", "B"),
                    "Razão A/B": float(v),
                }
                for i, v in enumerate(
                    base["data"]["judgments"][index][:9]
                    if mode == "computed"
                    else base["data"]["judgments"][index]
                )
            ]
            qedited = st.data_editor(
                qrows,
                disabled=["Questão", "Opção A", "Opção B"],
                hide_index=True,
                num_rows="fixed",
                key=f"edit_judgments_{index}_{mode}",
                width="stretch",
            )
        reason = st.text_area(
            "Motivo e premissas da simulação",
            placeholder="Ex.: testar um novo orçamento do robô, mantendo os demais indicadores.",
            key="edit_reason",
        )
        submitted = st.form_submit_button("Calcular cenário", type="primary", width="stretch")
    if submitted:
        try:
            performance = [[row[label] for label in config["alternatives"]] for row in edited]
            judgments = copy.deepcopy(base["data"]["judgments"])
            judgments[index][: len(qedited)] = [row["Razão A/B"] for row in qedited]
            candidate = revise(
                base,
                performance,
                judgments,
                weights,
                {"min_control": control, "max_damage": damage},
                mode,
                name,
                reason,
            )
            st.session_state.candidate = candidate
            st.session_state.calculation = calculate(candidate)
        except (ValueError, TypeError, KeyError) as exc:
            st.session_state.pop("candidate", None)
            st.session_state.pop("calculation", None)
            st.error(str(exc))
    current = st.session_state.get("candidate", base)
    calculation = st.session_state.get("calculation") or calculate(base)
    st.markdown("### Resultado calculado")
    st.caption(
        f"{current['name']} · {'Indicadores recalculados' if current['mode'] == 'computed' else 'Julgamentos registrados'}. Para atualizar após novas edições, clique em Calcular cenário."
    )
    ranking = rank(calculation["results"][-1]["priorities"], config["alternatives"])
    ref = calculate(base)["results"][-1]["priorities"]
    st.dataframe(
        [
            {
                "Posição": r["position"],
                "Alternativa": r["alternative"],
                "Prioridade (%)": round(r["priority"] * 100, 4),
                "Variação (p.p.)": round(
                    (r["priority"] - ref[config["alternatives"].index(r["alternative"])]) * 100, 4
                ),
                "Elegível": calculation["eligible"][config["alternatives"].index(r["alternative"])],
            }
            for r in ranking
        ],
        hide_index=True,
        width="stretch",
    )
    max_cr = max(m["cr"] for r in calculation["results"] for m in r["matrices"])
    if max_cr > config["consistency_limit"]:
        st.error(
            f"RC máxima {max_cr:.2%}: há julgamentos inconsistentes. O resultado é diagnóstico."
        )
    else:
        st.success(f"RC máxima: {max_cr:.2%}. Matrizes dentro do limite adotado.")
    if not all(calculation["eligible"]):
        st.warning(
            "Há alternativas fora dos limites agronômicos. Elas permanecem no diagnóstico; o ranking não implica recomendação."
        )
    cols = st.columns(3)
    if cols[0].button("Salvar versão local", type="primary", width="stretch"):
        try:
            path = save(current)
            st.success(f"Versão salva: {path.name}")
        except (ValueError, OSError) as exc:
            st.error(str(exc))
    cols[1].download_button(
        "Baixar cenário JSON",
        encode(current),
        file_name=f"cenario-{current['id'][:8]}.json",
        mime="application/json",
        width="stretch",
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["alternative", "priority", "position"])
    writer.writeheader()
    writer.writerows(ranking)
    cols[2].download_button(
        "Baixar ranking CSV",
        buffer.getvalue(),
        file_name="ranking.csv",
        mime="text/csv",
        width="stretch",
    )
    if "candidate" in st.session_state and st.button("Usar este cenário como nova referência"):
        open_document(st.session_state.candidate)
        st.rerun()

with compare_tab:
    st.markdown("### Referência e cenário atual")
    current = st.session_state.get("candidate", base)
    result = calculate(current)
    reference = calculate(base)
    fig, ax = plt.subplots(figsize=(7, 3.5))
    xs = np.arange(4)
    ax.bar(
        xs - 0.18,
        np.array(reference["results"][-1]["priorities"]) * 100,
        0.36,
        label="Referência",
        color="#0072B2",
    )
    ax.bar(
        xs + 0.18,
        np.array(result["results"][-1]["priorities"]) * 100,
        0.36,
        label="Cenário",
        color="#E69F00",
    )
    ax.set_xticks(xs, config["alternatives"])
    ax.set_ylabel("Prioridade (%)")
    ax.legend()
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    extra = (
        st.multiselect(
            "Comparar também cenários salvos",
            [p.name for p in files],
            format_func=lambda x: labels[x],
        )
        if files
        else []
    )
    comparisons = []
    for path in [p for p in files if p.name in extra]:
        try:
            doc = decode(path.read_text(encoding="utf-8"))
            r = calculate(doc)["results"][-1]
            comparisons.append(
                {
                    "Cenário": doc["name"],
                    **{
                        label: round(r["priorities"][i] * 100, 4)
                        for i, label in enumerate(configuration(doc)["alternatives"])
                    },
                }
            )
        except (ValueError, OSError) as exc:
            st.error(str(exc))
    if comparisons:
        st.dataframe(comparisons, hide_index=True, width="stretch")
    st.markdown("### Sensibilidade dos critérios")
    k = st.selectbox(
        "Critério", range(4), format_func=lambda i: config["criteria"][i], key="active_chart"
    )
    curve = result["sensitivity"]["criteria"][k]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for j, label in enumerate(config["alternatives"]):
        ax.plot(
            np.array(curve["weights"]) * 100, np.array(curve["priorities"])[:, j] * 100, label=label
        )
    ax.set_xlabel("Peso do critério (%)")
    ax.set_ylabel("Prioridade (%)")
    ax.legend()
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.caption(
        "Prioridades locais mantidas e demais pesos redistribuídos proporcionalmente. Esta exploração não altera os julgamentos registrados."
    )
    st.dataframe(
        [
            {
                "De (%)": round(x["start"] * 100, 3),
                "Até (%)": round(x["end"] * 100, 3),
                "Líder": config["alternatives"][x["leader"]],
            }
            for x in curve["leadership"]
        ],
        hide_index=True,
    )

with source_tab:
    st.write("**Origem preservada:**", base["source"]["filename"])
    st.code(base["source"]["sha256"], language=None)
    st.write("**Motivo desta versão:**", current["reason"])
    st.write("**Versão anterior:**", current["parent_id"] or "Importação original")
    if current["changes"]:
        st.dataframe(
            [
                {
                    "Campo": change["field"],
                    "Antes": json.dumps(change["before"], ensure_ascii=False),
                    "Depois": json.dumps(change["after"], ensure_ascii=False),
                }
                for change in current["changes"]
            ],
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Sem intervenções registradas nesta versão.")
    with st.expander("Histórico das versões anteriores"):
        if current.get("history"):
            st.dataframe(
                [
                    {
                        "Versão": entry["id"][:8],
                        "Cenário": entry["name"],
                        "Data UTC": entry["created_utc"],
                        "Motivo": entry["reason"],
                    }
                    for entry in current["history"]
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("Esta é a importação original.")
    with st.expander("Fontes dos indicadores na importação"):
        st.json(base["data"]["sources"])
    with st.expander("Alertas e limitações científicas"):
        for warning in result["warnings"]:
            st.warning(warning)
        st.caption(
            "Prioridades AHP expressam preferências condicionais. Simulações não constituem observações de campo nem aprovação científica do artigo."
        )

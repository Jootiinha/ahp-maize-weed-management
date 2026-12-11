import { state } from "./state.js";
import { esc, heading, button, card } from "./ui.js";
import { performance, eligibilityFields } from "./collection.js";

export function pendingItems(snapshot, edit) {
  const c = snapshot.config, items = [];
  const empty = (v) => v == null || v === "" || (typeof v === "string" && !v.trim());
  (c.definition.questions || []).forEach((q, index) => {
    if (q.required && empty(edit.answers[q.id]))
      items.push({ kind: "context", index, label: `Contexto · ${q.label}` });
  });
  c.indicators.forEach((indicator, index) => c.alternatives.forEach((name, alternative) => {
    if (empty(edit.performance[index][alternative]))
      items.push({ kind: "performance", index, alternative, label: `${indicator.name} · ${name} · Valor` });
    if (c.provenance?.required) {
      const key = `${c.definition.alternatives[alternative].id}/${indicator.id}`;
      const labels = { classification: "Classificação", source: "Fonte", notes: "Método e premissas" };
      for (const [field, label] of Object.entries(labels))
        if (empty(edit.provenance[key]?.[field]))
          items.push({ kind: "source", index, alternative, key, field, label: `${indicator.name} · ${name} · ${label}` });
    }
  }));
  edit.questions.forEach((rows, participant) => rows.forEach((r, index) => {
    if ((edit.mode === "recorded" || c.question_specs[index].kind !== "alternatives") &&
        (empty(r.Escolha) || empty(r.Intensidade)))
      items.push({ kind: "comparison", participant, index, label: `${c.participants[participant]} · ${r.Questão} · ${r["Opção A"]} / ${r["Opção B"]}` });
  }));
  return items;
}

export function pendingFields(snapshot, edit) {
  return pendingItems(snapshot, edit).length;
}

export function pendingList(items) {
  return items.length ? card("Pendências da coleta", `<p>Selecione um campo para continuar seu preenchimento.</p><ul class="review-list">${items.map((item, index) => `<li>${button(esc(item.label), "pending-field", false, `data-index="${index}"`)}</li>`).join("")}</ul>`) : "";
}
export function simulation() {
  const e = state.edit,
    c = state.snapshot.config;
  const items = pendingItems(state.snapshot, e), missing = items.length;
  return (
    heading(
      "Executar simulação",
      "Confira o cenário e execute a análise com os dados cadastrados.",
      button("Todos os cenários", "scenarios"),
    ) +
    card(
      "Cenário",
      `<div class="field"><label for="scenario-name">Nome do cenário</label><input id="scenario-name" data-edit="name" value="${esc(e.name)}"></div><div class="field"><label for="scenario-reason">Descrição desta simulação</label><textarea id="scenario-reason" data-edit="reason" placeholder="Descreva o que será avaliado…">${esc(e.reason)}</textarea></div><p>${c.participants.length} participante(s) · ${c.alternatives.length} alternativas · ${c.indicators.length} indicadores</p><p class="hint">${missing ? `${missing} campo(s) de coleta ainda não preenchido(s). Revise os dados antes de executar.` : "Campos de coleta preenchidos. Os dados serão validados ao executar."}</p><div class="actions">${button("Executar simulação", "calculate", true)}${button("Revisar dados", "collect")}${state.snapshot.result ? button("Ver última simulação", "results") : ""}</div>`,
    ) +
    pendingList(items) +
    `<details class="secondary-section" data-section="simulation-1"><summary>Configurações avançadas</summary>` +
    card(
      "Base do cálculo",
      `<label for="mode">Como calcular as comparações</label><select id="mode"><option value="recorded" ${e.mode === "recorded" ? "selected" : ""}>Manter julgamentos registrados</option><option value="computed" ${e.mode === "computed" ? "selected" : ""}>Recalcular pelos indicadores</option></select><p class="hint">${e.mode === "computed" ? "As alternativas são recalculadas pelos indicadores. As preferências dos critérios são preservadas." : "São usadas as respostas registradas de cada participante."}</p>`,
    ) +
    card(
      "Indicadores do cenário",
      performance(state.snapshot.document.draft || e.mode === "computed"),
    ) +
    card(
      "Pesos dos participantes",
      c.participants
        .map(
          (p, i) =>
            `<div class="field"><label for="weight-${i}">${esc(p)}</label><input id="weight-${i}" data-weight="${i}" type="number" min="0" step="0.1" value="${esc(e.weights[i])}"></div>`,
        )
        .join(""),
    ) +
    (Object.keys(e.limits).length
      ? card("Limites de elegibilidade", eligibilityFields())
      : "") +
    "</details>"
  );
}

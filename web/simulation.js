import { state } from "./state.js";
import { esc, heading, button, card } from "./ui.js";
import { performance, eligibilityFields } from "./collection.js";

export function pendingFields(snapshot, edit) {
  let count = edit.performance
    .flat()
    .filter((v) => v === null || v === "").length;
  count += (snapshot.config.definition.questions || []).filter(
    (q) =>
      q.required && (edit.answers[q.id] == null || edit.answers[q.id] === ""),
  ).length;
  count += edit.questions.flatMap((rows) =>
    rows.filter(
      (r, i) =>
        (edit.mode === "recorded" ||
          snapshot.config.question_specs[i].kind !== "alternatives") &&
        (r.Escolha == null || r.Intensidade == null),
    ),
  ).length;
  if (snapshot.config.provenance?.required)
    count += Object.values(edit.provenance).reduce(
      (sum, source) =>
        sum +
        ["classification", "source", "notes"].filter((f) => !source[f]?.trim())
          .length,
      0,
    );
  return count;
}
export function simulation() {
  const e = state.edit,
    c = state.snapshot.config;
  const missing = pendingFields(state.snapshot, e);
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

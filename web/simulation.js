import { state } from "./state.js";
import { esc, heading, button, card } from "./ui.js";
import { performance, eligibilityFields } from "./collection.js";

export function simulation() {
  const e = state.edit,
    c = state.snapshot.config;
  return (
    heading(
      state.snapshot.document.draft ? "Revisar e calcular" : "Simular cenário",
      "Mude uma premissa por vez, registre o motivo e compare com a referência aberta.",
      button("Calcular cenário", "calculate", true),
    ) +
    '<p><a href="#resultados">← Voltar aos resultados</a></p>' +
    `<details class="secondary-section" data-section="simulation-1"><summary>Configurações avançadas de cálculo</summary>` +
    card(
      "Como calcular as comparações",
      `<label for="mode">Base do cálculo</label><select id="mode"><option value="recorded" ${e.mode === "recorded" ? "selected" : ""}>Manter julgamentos registrados</option><option value="computed" ${e.mode === "computed" ? "selected" : ""}>Recalcular pelos indicadores</option></select><p class="hint">${e.mode === "computed" ? "Mantém as preferências dos critérios e subcritérios; recalcula as alternativas com a regra do estudo. Julgamentos originais são preservados." : "Usa as escolhas registradas no questionário. Indicadores completos são necessários para validação e elegibilidade."}</p>`,
    ) +
    "</details>" +
    card(
      "Indicadores do cenário",
      performance(state.snapshot.document.draft || e.mode === "computed"),
    ) +
    `<div class="grid two">${card("Pesos dos participantes", c.participants.map((p, i) => `<div class="field"><label for="weight-${i}">${esc(p)}</label><input id="weight-${i}" data-weight="${i}" type="number" min="0" step="0.1" value="${esc(e.weights[i])}"></div>`).join("") + '<p class="hint">Os pesos são normalizados no cálculo. Peso zero exclui a contribuição do participante.</p>')}${card("Identificação do cenário", `<div class="field"><label for="scenario-name">Nome</label><input id="scenario-name" data-edit="name" value="${esc(e.name)}"></div><div class="field"><label for="scenario-reason">Motivo e premissas</label><textarea id="scenario-reason" data-edit="reason" placeholder="Descreva o que deseja avaliar…">${esc(e.reason)}</textarea></div>${eligibilityFields()}`)}</div>` +
    `<div class="actions">${button("Calcular cenário", "calculate", true)}${button("Salvar como rascunho", "draft")}</div><p class="hint">Simulações não representam novas medições nem validações dos participantes. O cálculo não modifica o artigo científico.</p>`
  );
}

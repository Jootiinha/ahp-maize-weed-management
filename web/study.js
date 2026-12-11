import { state } from "./state.js";
import {
  esc,
  heading,
  button,
  card,
  metric,
  warnings,
  uploadBox,
} from "./ui.js";
import { versions } from "./versions.js";

export function overview() {
  if (!state.snapshot)
    return (
      heading(
        "Cenário",
        "Cadastre os dados, execute a simulação e consulte os resultados.",
      ) +
      card(
        "Começar",
        '<p>Cadastre seu cenário e preencha as respostas dos participantes.</p><div class="actions">' +
          button("Cadastrar cenário", "new", true) +
          button("Todos os cenários", "scenarios") +
          "</div>",
      )
    );
  const { config: c, document: d, result: r } = state.snapshot;
  return (
    heading(
      esc(state.edit.name || d.name),
      "Cenário aberto. Continue o cadastro ou execute uma simulação.",
      button("Todos os cenários", "scenarios"),
    ) +
    card(
      "Cenário",
      `<div class="grid three">${metric("Participantes", c.participants.length, "Respostas individuais")}${metric("Alternativas", c.alternatives.length, "Opções comparadas")}${metric("Indicadores", c.indicators.length, `${c.criteria.length} critérios`)}</div><div class="actions spaced">${button("Preencher dados", "collect")}${button("Executar simulação", "simulate", true)}${r ? button("Ver dados da simulação", "results") : ""}</div><p class="hint">${state.dirty ? (r ? "Há alterações posteriores à última simulação." : "Cadastro em andamento; este cenário ainda não foi simulado.") : r ? "Este cenário possui uma simulação salva." : "Este cenário ainda não foi simulado."}</p>`,
    ) +
    `<details class="secondary-section" data-section="scenario-structure"><summary>Estrutura e opções do cenário</summary><ul>${c.definition.criteria.map((k) => `<li><strong>${esc(k.label)}</strong>: ${k.indicators.map((s) => esc(s.label)).join(" · ")}</li>`).join("")}</ul>${button("Cadastrar outro cenário", "new")}${button("Duplicar estrutura", "duplicate-study")}</details>` +
    `<details class="secondary-section" data-section="study-1"><summary>Versões, arquivos e histórico</summary>${versions()}</details>`
  );
}

const normalized = (text) =>
  String(text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
function entries() {
  const studies = (state.bootstrap?.studies || []).map((s) => ({
    ...s,
    kind: s.has_result ? (s.pending ? "pending" : "simulated") : "draft",
  }));
  const currentVersions = new Set(studies.map((s) => s.latest_version_id));
  const history = (state.bootstrap?.saved || [])
    .filter((v) => !currentVersions.has(v.id))
    .map((v) => ({
      ...v,
      id: `version-${v.id}`,
      version_id: v.id,
      title: v.name,
      updated_utc: v.created_utc,
      kind: v.draft ? "draft" : "simulated",
      has_result: !v.draft,
      historical: true,
    }));
  return [
    ...studies,
    ...history,
    ...(state.bootstrap?.setups || []).map((s) => ({
      ...s,
      name: s.title,
      kind: "setup",
    })),
  ].sort((a, b) => b.updated_utc.localeCompare(a.updated_utc));
}
export function scenarioRows() {
  const labels = {
    setup: "Cadastro em andamento",
    draft: "Não simulado",
    simulated: "Simulado",
    pending: "Simulado · dados alterados",
  };
  const filtered = entries().filter(
    (s) =>
      (!state.scenarioFilter || s.kind === state.scenarioFilter) &&
      normalized(`${s.name} ${s.title}`).includes(
        normalized(state.scenarioQuery),
      ),
  );
  if (!filtered.length)
    return '<p class="muted">Nenhum cenário encontrado.</p>';
  return filtered
    .map(
      (s) =>
        `<article class="version" data-scenario-id="${esc(s.id)}"><div><h2>${esc(s.name)}</h2><p class="hint">${labels[s.kind]}${s.historical ? " · Versão salva" : ""} · ${new Date(s.updated_utc).toLocaleString("pt-BR")}</p></div><div class="actions">${s.historical ? button(s.has_result ? "Ver simulação" : "Abrir rascunho", "open", s.has_result, `data-id="${esc(s.version_id)}"`) : s.kind === "setup" ? button("Continuar cadastro", "open-setup", false, `data-id="${esc(s.id)}"`) : button("Abrir cenário", "open-study", false, `data-id="${esc(s.id)}"`) + button("Simular", "run-scenario", false, `data-id="${esc(s.id)}"`) + (s.has_result ? button(s.pending ? "Ver última simulação" : "Ver simulação", "view-simulation", true, `data-id="${esc(s.id)}"`) : "")}</div></article>`,
    )
    .join("");
}
export function scenarioList() {
  return (
    heading(
      "Todos os cenários",
      "Abra um cenário, continue um cadastro ou consulte uma simulação salva.",
      button("Cadastrar cenário", "new", true),
    ) +
    `<div class="toolbar"><label>Buscar cenário<input id="scenario-search" type="search" value="${esc(state.scenarioQuery)}" placeholder="Nome do cenário"></label><label>Situação<select id="scenario-status">${[
      ["", "Todas"],
      ["setup", "Cadastro em andamento"],
      ["draft", "Não simulado"],
      ["simulated", "Simulado"],
      ["pending", "Dados alterados após simulação"],
    ]
      .map(
        ([value, label]) =>
          `<option value="${value}" ${state.scenarioFilter === value ? "selected" : ""}>${label}</option>`,
      )
      .join(
        "",
      )}</select></label>${button("Atualizar", "refresh-scenarios")}</div>` +
    `<section id="scenario-items" aria-live="polite">${scenarioRows()}</section>` +
    warnings(state.bootstrap?.warnings || []) +
    `<details class="secondary-section" data-section="study-import"><summary>Importar dados existentes</summary>${uploadBox()}</details>`
  );
}

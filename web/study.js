import { state } from "./state.js";
import {
  esc,
  heading,
  button,
  card,
  metric,
  warnings,
  uploadBox,
  library,
} from "./ui.js";
import { bars } from "./charts.js";
import { versions } from "./versions.js";

export function overview() {
  let content = heading(
    "Estudos e cenários",
    "Colete dados, compare alternativas e acompanhe suas versões.",
  );
  if (!state.snapshot) {
    content += `<section class="hero"><div><h2>Começar um estudo</h2><p>Cadastre participantes, alternativas e critérios aqui mesmo, ou importe um estudo existente.</p></div><div class="actions">${button("Cadastrar estudo", "new", true)}${state.bootstrap?.workbook_available ? button("Importar planilha do projeto", "project") : ""}</div></section>`;
    content += `<div class="grid two">${card("Seus arquivos", uploadBox())}${card(
      "Como funciona",
      `<ol class="flow-list">${[
        [
          "Defina o estudo",
          "Participantes, alternativas e critérios pela tela.",
        ],
        ["Registre a coleta", "Indicadores, escolhas e justificativas."],
        ["Explore cenários", "Mude premissas e confira o ranking."],
        ["Continue quando quiser", "A coleta é salva automaticamente."],
      ]
        .map(
          (x, i) =>
            `<li><span class="flow-num">0${i + 1}</span><div>${x[0]}<small>${x[1]}</small></div></li>`,
        )
        .join("")}</ol>`,
    )}</div>`;
  } else {
    const { config: c, document: d, result: r } = state.snapshot;
    content = heading(
      "Estudo",
      esc(d.name),
      `${button("Duplicar estrutura", "duplicate-study")}${button("Coletar dados", "collect")}${button("Ver resultados", "results", true)}`,
    );
    content += `<div class="grid four spaced">${metric("Participantes", c.participants.length, "Pesos configuráveis")}${metric("Alternativas", c.alternatives.length, "Tecnologias em comparação")}${metric("Critérios", c.criteria.length, `${c.indicators.length} indicadores de desempenho`)}${metric("Comparações por participante", c.question_specs.length, "Todas disponíveis no questionário")}</div>`;
    content += `<div class="grid two">${card("Estrutura da decisão", `<div class="hierarchy">${c.definition.criteria.map((k) => `<div class="hierarchy-row"><strong>${esc(k.label)}</strong><small>${k.indicators.map((s) => esc(s.label)).join(" · ")}</small></div>`).join("")}</div>`)}${card("Resultado da última versão calculada", r ? bars(r.results.at(-1).priorities, c.alternatives) : '<p class="muted">A coleta ainda não foi concluída. Nenhum ranking é apresentado para dados incompletos.</p>', r ? '<a href="#resultados">Ver resultados →</a>' : '<a href="#coleta">Continuar coleta →</a>')}</div>`;
    content += warnings(r ? r.warnings : d.data.warnings || []);
    content += card(
      "Abrir outro estudo",
      `<div class="actions spaced">${button("Cadastrar estudo", "new")}${state.bootstrap?.workbook_available ? button("Importar planilha do projeto", "project") : ""}</div>${uploadBox()}`,
    );
  }
  const studies = state.bootstrap?.studies || [];
  const setups = state.bootstrap?.setups || [];
  const libraryContent = studies
    .map(
      (s) =>
        `<div class="version"><div><strong>${esc(s.name)}</strong><small>${esc(s.title)} · ${s.draft ? "Coleta em andamento" : "Resultado calculado"} · ${new Date(s.updated_utc).toLocaleString("pt-BR")}</small></div>${button("Continuar", "open-study", false, `data-id="${esc(s.id)}"`)}</div>`,
    )
    .join("");
  const setupsContent = setups
    .map(
      (s) =>
        `<div class="version"><div><strong>${esc(s.title)}</strong><small>Cadastro em andamento</small></div>${button("Continuar cadastro", "open-setup", false, `data-id="${esc(s.id)}"`)}</div>`,
    )
    .join("");
  return (
    content +
    card(
      "Estudos neste computador",
      libraryContent + setupsContent ||
        "<p>Nenhum estudo cadastrado ainda.</p>",
    ) +
    (state.snapshot
      ? `<details class="secondary-section" data-section="study-1"><summary>Versões, arquivos e histórico</summary>${versions()}</details>`
      : card("Versões locais", library())) +
    warnings(state.bootstrap?.warnings || [])
  );
}

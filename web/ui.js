import { state } from "./state.js";

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [
  ...root.querySelectorAll(selector),
];
export const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
export const num = (value, digits = 2) =>
  Number(value).toLocaleString("pt-BR", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  });
export const pct = (value) => `${num(value * 100)}%`;

export function heading(title, description, actions = "") {
  return `<div class="page-head"><div><div class="eyebrow">${state.snapshot ? esc(state.snapshot.config.definition.title) : "Análise multicritério"}</div><h1>${title}</h1><p class="muted">${description}</p></div>${actions ? `<div class="actions">${actions}</div>` : ""}</div>`;
}

export function button(label, actionName, primary = false, extra = "") {
  return `<button ${primary ? 'class="primary"' : ""} data-action="${actionName}" ${extra}>${label}</button>`;
}

export function card(title, content, extra = "") {
  return `<section class="card"><div class="card-head"><h2>${title}</h2>${extra}</div>${content}</section>`;
}

export function table(headers, rows) {
  return `<div class="table-wrap"><table><thead><tr>${headers.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

export function metric(label, value, detail) {
  return `<div class="metric"><span>${label}</span><strong>${value}</strong><small>${detail}</small></div>`;
}

export function warnings(items) {
  return items.length
    ? `<details class="alert"><summary>${items.length} aviso(s) de dados e metodologia</summary><ul>${items.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></details>`
    : "";
}

export function needStudy() {
  return `<section class="card empty"><h2>Abra um cenário para continuar</h2><p>Cadastre um cenário ou abra um cenário salvo.</p>${button("Todos os cenários", "scenarios", true)}</section>`;
}

export function uploadBox() {
  return `<div class="upload-card"><h3>Importar um arquivo</h3><p class="hint spaced">Planilha Excel, cenário JSON ou definição YAML.</p><label for="upload" class="hint">Arquivo do estudo</label><input class="file-input" id="upload" type="file" accept=".xlsx,.xlsm,.json,.yaml,.yml"><p class="hint">Até 32 MB · O arquivo original é preservado.</p></div>`;
}

export function backupControls() {
  return card("Backup da biblioteca", `<p>Baixe todos os cenários, versões, coletas em andamento e cadastros deste computador.</p><div class="actions">${button("Baixar backup completo", "backup-library")}</div><label for="restore-backup">Restaurar backup da biblioteca</label><input id="restore-backup" type="file" accept=".json"><p class="hint">Selecione o arquivo .ahp-backup.json baixado pelo portal (até 32 MB). A restauração acrescenta registros sem substituir os atuais. Havendo conflito, nenhum dado é restaurado.</p>`);
}

export function library() {
  const saved = state.bootstrap?.saved || [];
  return saved.length
    ? saved
        .map(
          (doc) =>
            `<div class="version"><div><strong>${esc(doc.name)}</strong><small>${new Date(doc.created_utc).toLocaleString("pt-BR")} · ${doc.draft ? "Rascunho" : doc.mode === "computed" ? "Indicadores recalculados" : "Julgamentos registrados"}</small></div>${button("Abrir", "open", false, `data-id="${esc(doc.id)}"`)}</div>`,
        )
        .join("")
    : '<p class="muted hint">Nenhuma versão salva neste computador. Suas versões aparecerão aqui.</p>';
}

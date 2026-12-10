import { state } from "./state.js";
import { esc, heading, button, card, table, library } from "./ui.js";

export function versions() {
  const d = state.snapshot.document;
  return (
    heading(
      "Versões e arquivos",
      "Salve a coleta parcial ou uma versão calculada. Cada gravação preserva as versões anteriores.",
    ) +
    card(
      "Versão em trabalho",
      `<h3>${esc(d.name)}</h3><p class="hint spaced">${d.draft ? "Coleta parcial" : d.mode === "computed" ? "Alternativas recalculadas pelos indicadores" : "Julgamentos registrados"} · ${new Date(d.created_utc).toLocaleString("pt-BR")}</p><div class="actions">${state.dirty || d.draft ? button("Salvar rascunho", "draft", true) : button("Salvar versão local", "save", true)}${button("Baixar JSON da versão", "json")}${state.snapshot.result ? button("Baixar ranking CSV", "csv") : ""}${button("Usar como referência de comparação", "reference")}</div><p class="hint">Downloads representam a versão ${d.id.slice(0, 8)}. ${state.dirty ? "Salve um rascunho ou recalcule para incluir as alterações da tela." : "O JSON pode ser reaberto e processado pela CLI."}</p>`,
    ) +
    card("Biblioteca local", library()) +
    card(
      "Origem e rastreabilidade",
      `<p><strong>${esc(d.source.filename)}</strong></p><p class="source-hash">SHA-256: ${esc(d.source.sha256)}</p><p class="source-hash">Versão: ${esc(d.id)}<br>Versão anterior: ${esc(d.parent_id || "Nenhuma")}</p><details><summary>Definição do estudo congelada nesta versão</summary><pre class="source-hash">${esc(JSON.stringify(d.data.definition, null, 2))}</pre></details>`,
    ) +
    card(
      "Histórico de alterações",
      `<div class="history">${[...d.history, d]
        .reverse()
        .map(
          (v) =>
            `<details><summary>${esc(v.name)} · ${new Date(v.created_utc).toLocaleString("pt-BR")}</summary><p>${esc(v.reason)}</p><pre>${esc(JSON.stringify(v.changes, null, 2))}</pre></details>`,
        )
        .join("")}</div>`,
    ) +
    (d.retired_participants?.length
      ? card(
          "Participantes arquivados",
          table(
            ["ID", "Nome", "Arquivado em"],
            d.retired_participants.map((p) => [
              esc(p.id),
              esc(p.label),
              esc(new Date(p.retired_utc).toLocaleString("pt-BR")),
            ]),
          ),
        )
      : "")
  );
}

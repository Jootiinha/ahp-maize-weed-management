import { state } from "./state.js";
import { esc, heading, button, card, table, library, backupControls } from "./ui.js";

export function historyRows(changes, config) {
  const labels = {
    mode: "Modo de cálculo", weights: "Pesos dos participantes", judgments: "Comparações",
    eligibility: "Elegibilidade", min_control: "Controle mínimo (%)", max_damage: "Dano máximo (%)",
    question_reasons: "Justificativas", collection_answers: "Respostas de contexto",
    indicator_provenance: "Origem dos indicadores", documentary_reviews: "Reconciliação documental",
    participants: "Participantes", collection_definition: "Definição da coleta (hash)",
    collection_draft: "Rascunho de coleta", classification: "Classificação", source: "Fonte",
    notes: "Observações e premissas", reference_date: "Data de referência", evidence: "Evidência",
    decision: "Decisão", reviewer: "Responsável", date: "Data", status: "Estado", label: "Nome",
    weight: "Peso", id: "Identificador",
  };
  const sourceLabel = (key) => {
    const [aid, sid] = key.split("/");
    const alternative = config.definition.alternatives.find((a) => a.id === aid);
    const indicator = config.indicators.find((s) => s.id === sid);
    return alternative && indicator ? `${alternative.label} · ${indicator.name}` : key;
  };
  const label = (field, path) => {
    let parts = [labels[field] || (field.includes("/") ? field.replace(/^[^/]+/, (sid) => config.indicators.find((s) => s.id === sid)?.name || sid) : field)];
    path.forEach((key, i) => {
      if (["weights", "judgments", "question_reasons"].includes(field) && i === 0)
        parts.push(config.participants[Number(key)] || `Participante ${Number(key) + 1}`);
      else if (field === "judgments" && i === 1) {
        const q = config.question_specs[Number(key)];
        parts.push(q ? `${q.id} · ${q.left} / ${q.right}` : `Comparação ${Number(key) + 1}`);
      } else if (field === "collection_answers" && i === 0)
        parts.push(config.definition.questions?.find((q) => q.id === key)?.label || key);
      else if (field === "indicator_provenance" && i === 0) parts.push(sourceLabel(key));
      else parts.push(labels[key] || (/^\d+$/.test(key) ? `Item ${Number(key) + 1}` : key));
    });
    return parts.join(" · ");
  };
  const value = (v, field) => {
    if (v === undefined || v === null) return '<span class="muted">Ausente</span>';
    if (v === "") return '<span class="muted">Vazio</span>';
    if (typeof v === "boolean") return v ? "Sim" : "Não";
    if (field === "mode") return v === "computed" ? "Recalcular pelos indicadores" : v === "recorded" ? "Manter julgamentos registrados" : esc(v);
    return esc(typeof v === "object" ? JSON.stringify(v) : v);
  };
  const rows = [];
  function walk(field, before, after, path = []) {
    if (JSON.stringify(before) === JSON.stringify(after)) return;
    const object = (v) => v !== null && typeof v === "object";
    if ((object(before) || before == null) && (object(after) || after == null) && (object(before) || object(after))) {
      const keys = new Set([...Object.keys(before || {}), ...Object.keys(after || {})]);
      if (keys.size) {
        for (const key of keys) walk(field, before?.[key], after?.[key], [...path, key]);
        return;
      }
    }
    rows.push([esc(label(field, path)), value(before, field), value(after, field)]);
  }
  for (const change of changes || []) walk(String(change.field || "Alteração"), change.before, change.after);
  return rows;
}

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
    backupControls() +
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
            `<details><summary>${esc(v.name)} · ${new Date(v.created_utc).toLocaleString("pt-BR")}</summary><p class="history-value">${esc(v.reason)}</p>${historyRows(v.changes, state.snapshot.config).length ? `<div class="history-values">${table(["Campo", "Valor anterior", "Novo valor"], historyRows(v.changes, state.snapshot.config))}</div>` : '<p class="hint">Nenhuma alteração de dados registrada nesta versão.</p>'}<details><summary>Consultar registro original em JSON</summary><pre>${esc(JSON.stringify(v.changes, null, 2))}</pre></details></details>`,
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

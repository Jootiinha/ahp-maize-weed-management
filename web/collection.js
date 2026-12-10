import { state } from "./state.js";
import { esc, num, heading, button, card, table } from "./ui.js";

export function performance(editable) {
  const c = state.snapshot.config;
  return table(
    ["Indicador / unidade", ...c.alternatives],
    c.indicators.map((s, i) => [
      `<strong>${esc(s.name)}</strong><small>${esc(s.unit)} · ${s.benefit ? "Maior é melhor" : "Menor é melhor"}</small>`,
      ...c.alternatives.map((a, j) =>
        editable
          ? `<input type="number" step="any" min="0" ${s.unit === "%" ? 'max="100"' : ""} aria-label="${esc(s.name)} — ${esc(a)}" data-perf="${i},${j}" value="${esc(state.edit.performance[i][j])}">`
          : state.edit.performance[i][j] == null
            ? '<span class="muted">Pendente</span>'
            : num(state.edit.performance[i][j], 4),
      ),
    ]),
  );
}

export function provenanceForm() {
  const { config: c, sources = [] } = state.snapshot;
  const fields = [
    ["classification", "Classificação"],
    ["source", "Fonte e data de obtenção"],
    ["notes", "Premissas, método e limitações"],
    ["reference_date", "Data-base / referência temporal"],
    ["evidence", "Arquivo, documento ou registro de evidência"],
  ];
  return card(
    "Origem dos indicadores",
    `<p class="hint spaced">${c.provenance?.required ? "Classificação, fonte e premissas são obrigatórias para concluir a coleta." : "Registre como cada valor foi obtido."} Os registros importados permanecem preservados; alterações ficam nesta versão.</p><label for="source-alternative">Alternativa</label><select id="source-alternative">${c.alternatives.map((a, i) => `<option value="${i}" ${i === state.sourceAlternative ? "selected" : ""}>${esc(a)}</option>`).join("")}</select><div class="source-editor">${sources
      .filter((r) => r.alternative === state.sourceAlternative)
      .map(
        (r) =>
          `<details class="source-record"><summary>${esc(c.indicators.find((i) => i.id === r.indicator)?.name || r.indicator)} · ${r.value_status === "scenario" ? "Valor simulado · " : ""}${esc(state.edit.provenance[r.key]?.classification || "Origem pendente")}</summary>${r.value_status === "scenario" ? `<p class="alert info">Valor alterado no cenário. O valor da fonte (${esc(r.original_value)}) e sua classificação permanecem preservados nos registros originais.</p>` : ""}${fields
            .map(([field, label]) => {
              const value = state.edit.provenance[r.key]?.[field] || "";
              const attrs = `data-sourcekey="${esc(r.key)}" data-sourcefield="${field}" aria-label="${esc(label)} · ${esc(r.key)}"`;
              return `<div class="field"><label>${esc(label)}</label>${field === "classification" && c.provenance?.classifications?.length ? `<select ${attrs}><option value="">Selecione…</option>${c.provenance.classifications.map((v) => `<option ${value === v ? "selected" : ""}>${esc(v)}</option>`).join("")}</select>` : `<textarea ${attrs} rows="2">${esc(value)}</textarea>`}</div>`;
            })
            .join("")}</details>`,
      )
      .join("")}</div>`,
  );
}

export function documentaryForm() {
  const rows = state.snapshot.documentary_reviews || [];
  if (!rows.length) return "";
  return card(
    "Reconciliação documental",
    `<p class="hint spaced">As declarações abaixo divergem entre a fonte e o relato do pesquisador. Registrar uma reconciliação não comprova validade experimental nem altera a planilha.</p>${rows
      .map((r) => {
        const review = state.edit.documentary_reviews[r.id] || {};
        return `<details class="source-record"><summary>${esc(r.topic)} · ${review.status === "documented" ? "Reconciliação registrada" : "Pendente"}</summary><p class="hint">Fonte (${esc(r.source_location)}): ${esc(r.source_statement)}</p><p class="hint spaced">Relato do pesquisador: ${esc(r.researcher_statement)}</p><div class="field"><label>Estado</label><select data-reviewkey="${esc(r.id)}" data-reviewfield="status" aria-label="Estado · ${esc(r.topic)}"><option value="pending">Pendente</option><option value="documented" ${review.status === "documented" ? "selected" : ""}>Reconciliação documentada (declaração do responsável)</option></select></div>${[
          ["decision", "Decisão e classificação adotada"],
          ["reviewer", "Responsável pela reconciliação"],
          ["date", "Data (AAAA-MM-DD)"],
          ["evidence", "Documento ou evidência que fundamenta a decisão"],
          ["notes", "Ressalvas e limitações"],
        ]
          .map(
            ([field, label]) =>
              `<div class="field"><label>${label}</label><${field === "date" ? 'input type="date"' : 'textarea rows="2"'} data-reviewkey="${esc(r.id)}" data-reviewfield="${field}" aria-label="${esc(label)} · ${esc(r.topic)}" ${field === "date" ? `value="${esc(review[field])}">` : `>${esc(review[field])}</textarea>`}</div>`,
          )
          .join("")}</details>`;
      })
      .join("")}`,
  );
}

export function eligibilityFields() {
  return (
    Object.entries(state.edit.limits)
      .map(
        ([k, v]) =>
          `<div class="field"><label for="limit-${esc(k)}">${esc(k === "min_control" ? "Controle mínimo (%)" : k === "max_damage" ? "Dano máximo à cultura (%)" : k)}</label><input id="limit-${esc(k)}" data-limit="${esc(k)}" type="number" min="0" max="100" step="any" value="${esc(v)}"></div>`,
      )
      .join("") ||
    '<p class="hint">Sem filtro agronômico configurado. A elegibilidade não será avaliada.</p>'
  );
}

export function collect() {
  const { config: c, document: d } = state.snapshot;
  const answers = state.edit.answers;
  const fields = (c.definition.questions || [])
    .map((q) => {
      let input;
      const attrs = `id="answer-${esc(q.id)}" data-answer="${esc(q.id)}" ${q.required ? 'aria-required="true"' : ""}`;
      if (q.type === "select" || q.type === "boolean") {
        const options =
          q.type === "boolean"
            ? [
                [true, "Sim"],
                [false, "Não"],
              ]
            : q.options.map((v) => [v, v]);
        input = `<select ${attrs}><option value="">Selecione…</option>${options.map(([v, label]) => `<option value="${esc(v)}" ${answers[q.id] === v ? "selected" : ""}>${esc(label)}</option>`).join("")}</select>`;
      } else if (q.type === "number")
        input = `<input ${attrs} type="number" step="any" ${q.min != null ? `min="${q.min}"` : ""} ${q.max != null ? `max="${q.max}"` : ""} value="${esc(answers[q.id])}">`;
      else
        input = `<textarea ${attrs} rows="2">${esc(answers[q.id])}</textarea>`;
      return `<div class="field"><label for="answer-${esc(q.id)}">${esc(q.label)} ${q.unit ? `<span class="optional">(${esc(q.unit)})</span>` : ""}${q.required ? " *" : ""}</label>${input}</div>`;
    })
    .join("");
  return (
    heading(
      "Coleta de dados",
      "Preencha os dados do estudo e confira os indicadores. As alterações são mantidas ao navegar entre as telas.",
      button("Ir para questionários", "questions", true),
    ) +
    `<details class="secondary-section" data-section="collection-1"><summary>Configuração avançada da coleta</summary>` +
    card(
      "Definição da coleta",
      '<details><summary>Atualizar perguntas e regras pelo YAML</summary><p class="hint spaced">Cria uma nova versão, mantendo as respostas existentes. Adota perguntas, exigências de fonte e limites iniciais quando ausentes. Hierarquia e participantes são preservados.</p><label for="collection-reason">Motivo</label><input id="collection-reason" placeholder="Ex.: completar a coleta do estudo original"><div class="actions spaced"></div>' +
        button("Aplicar definição de coleta", "collection") +
        "</details>",
    ) +
    "</details>" +
    card(
      "Perguntas de caracterização",
      fields ||
        '<p class="muted">Este YAML não define perguntas de caracterização.</p>',
    ) +
    card(
      "Indicadores de desempenho",
      performance(d.draft || state.edit.mode === "computed"),
      `<span class="badge">${d.draft ? "Coleta inicial" : state.edit.mode === "computed" ? "Editável no cenário" : "Fonte de referência"}</span>`,
    ) +
    (!d.draft && state.edit.mode === "recorded"
      ? '<p class="hint spaced">Para simular mudanças nos indicadores, selecione “Recalcular pelos indicadores” em “Simular cenário”, nos resultados.</p>'
      : "") +
    `<details class="secondary-section" data-section="collection-2"><summary>Regras agronômicas</summary>${eligibilityFields()}</details>` +
    provenanceForm() +
    `<details class="secondary-section" data-section="collection-3"><summary>Reconciliação documental</summary>${documentaryForm()}</details>` +
    card(
      "Participantes do estudo",
      table(
        ["ID estável", "Participante", "Peso"],
        c.participant_ids.map((id, i) => [
          esc(id),
          esc(c.participants[i]),
          num(state.edit.weights[i]),
        ]),
      ) +
        '<details class="spaced"><summary>Atualizar participantes pelo questionario.yaml</summary><p class="hint spaced">As respostas existentes são associadas pelo ID. Novos participantes começam sem respostas; remoções são preservadas no histórico.</p><label for="roster-reason">Motivo da mudança</label><input id="roster-reason" placeholder="Ex.: inclusão de uma nova participante"><div class="actions spaced"></div>' +
        button("Aplicar participantes do YAML", "roster") +
        "</details>",
    ) +
    (d.data.farm?.length
      ? card(
          "Caracterização importada",
          table(
            ["Campo", "Valor", "Origem"],
            d.data.farm.map((r) => [esc(r.campo), esc(r.valor), esc(r.cell)]),
          ),
        )
      : "") +
    (d.data.sources?.length
      ? card(
          "Fontes e premissas dos indicadores",
          `<details><summary>Consultar ${d.data.sources.length} registros de origem</summary>${table(
            ["Alternativa", "Indicador", "Classificação", "Fonte / observação"],
            d.data.sources.map((r) => [
              esc(c.alternatives[r.alternative]),
              esc(r.indicator),
              esc(r.classification),
              `${esc(r.source)}<small>${esc(r.notes)}</small>`,
            ]),
          )}</details>`,
        )
      : "")
  );
}

export function questionnaires() {
  const c = state.snapshot.config;
  const rows = state.edit.questions[state.participant];
  const groups = [...new Set(rows.map((r) => r.Grupo))];
  const visible = rows
    .map((r, i) => [r, i])
    .filter(([r]) => !state.group || r.Grupo === state.group);
  const answered = rows.filter(
    (r) => r.Escolha != null && r.Intensidade != null,
  ).length;
  let previousGroup;
  return `<section class="questionnaire-page">
    <header class="questionnaire-heading"><h1>Comparações</h1><a href="#simulacao">Revisar e calcular →</a></header>
    <div class="toolbar"><div class="participant-tabs" role="group" aria-label="Participantes">${c.participants.map((p, i) => `<button data-action="participant" data-index="${i}" ${i === state.participant ? 'class="active" aria-pressed="true"' : 'aria-pressed="false"'}>${esc(p)}</button>`).join("")}</div><select id="question-group" aria-label="Filtrar grupo de questões"><option value="">Todos os grupos</option>${groups.map((g) => `<option ${g === state.group ? "selected" : ""}>${esc(g)}</option>`).join("")}</select></div>
    <div class="questionnaire-meta"><span><span id="answered">${answered}</span> de ${rows.length} respondidas${state.group ? ` · ${visible.length} questões neste grupo` : ""}</span><span>1 = igualdade · 2–9 = preferência crescente</span></div>
    ${state.edit.mode === "computed" ? `<p class="alert info">Recálculo por indicadores: apenas as ${c.preference_count} comparações de critérios e subcritérios são editáveis. As demais mostram o registro original.</p>` : ""}
    <div id="question-list">${visible
      .map(([r, i]) => {
        const locked =
          state.edit.mode === "computed" &&
          c.question_specs[i].kind === "alternatives";
        const groupHeading = previousGroup !== r.Grupo;
        previousGroup = r.Grupo;
        return `${groupHeading ? `<div class="question-group-heading"><h2>${esc(r.Grupo)}</h2><span>Preferência</span><span>Intensidade</span></div>` : ""}
        <article class="question compact-question">
          <div class="question-line">
            <span class="question-id">${esc(r.Questão)}</span>
            <div class="question-pair"><span><small>A</small>${esc(r["Opção A"])}</span><span><small>B</small>${esc(r["Opção B"])}</span></div>
            <label class="question-choice"><span>Preferência</span><select id="choice-${i}" aria-label="${esc(r.Questão)}: elemento preferido" data-question="${i}" data-qfield="Escolha" ${locked ? "disabled" : ""}><option value="">Pendente</option>${[
              ["A", "A"],
              ["Igual", "Igual"],
              ["B", "B"],
            ]
              .map(
                ([v, label]) =>
                  `<option value="${v}" ${r.Escolha === v ? "selected" : ""}>${label}</option>`,
              )
              .join("")}</select></label>
            <label class="question-intensity"><span>Intensidade</span><select id="intensity-${i}" aria-label="${esc(r.Questão)}: intensidade de Saaty" data-question="${i}" data-qfield="Intensidade" ${locked || r.Escolha === "Igual" ? "disabled" : ""}><option value="">—</option>${Array.from(
              { length: 9 },
              (_, k) => k + 1,
            )
              .map(
                (k) =>
                  `<option value="${k}" ${r.Intensidade === k ? "selected" : ""}>${k}</option>`,
              )
              .join("")}</select></label>
          </div>
          <details class="question-note"><summary><span class="note-preview">${esc(r.Justificativa || "Adicionar justificativa")}</span><span class="note-open-label">Justificativa</span><span class="note-action">${r.Justificativa ? "Editar" : ""}</span></summary><textarea id="reason-${i}" aria-label="Justificativa de ${esc(c.participants[state.participant])}, ${esc(r.Questão)}" data-question="${i}" data-qfield="Justificativa" rows="2">${esc(r.Justificativa)}</textarea></details>
          ${locked ? '<span class="readonly question-locked">Registro preservado · comparação recalculada no cenário</span>' : ""}
        </article>`;
      })
      .join("")}</div>
  </section>`;
}

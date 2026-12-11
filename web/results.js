import { state } from "./state.js";
import {
  esc,
  num,
  pct,
  heading,
  button,
  card,
  table,
  metric,
  warnings,
} from "./ui.js";
import { bars, curve } from "./charts.js";

export function comparisonCompatibility(current, reference) {
  const issues = [], differences = [];
  if (!reference?.result) return { compatible: false, issues: ["A referência não possui resultado calculado."], differences };
  const c = current.config, b = reference.config;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const d = c.definition, old = b.definition;
  if (d.id !== old.id || (d.objective || d.title) !== (old.objective || old.title))
    issues.push("Objetivo ou identificação do estudo diferente.");
  if (!same(d.alternatives, old.alternatives) || !same(c.alternatives, b.alternatives))
    issues.push("Alternativas, identificadores ou ordem diferentes.");
  if (!same(d.criteria, old.criteria) || !same(c.indicators, b.indicators))
    issues.push("Critérios, indicadores, unidades ou escalas diferentes.");
  if (!same(c.question_specs.map((q) => q.key), b.question_specs.map((q) => q.key)))
    issues.push("Estrutura das comparações diferente.");
  if (!same(d.participants, old.participants)) differences.push("Composição dos participantes");
  const normalized = (weights) => weights.map((w) => w / weights.reduce((s, v) => s + v, 0));
  if (!same(normalized(current.document.weights), normalized(reference.document.weights))) differences.push("Pesos dos participantes");
  if (current.document.mode !== reference.document.mode) differences.push("Modo de cálculo");
  if (!same(c.eligibility, b.eligibility)) differences.push("Limites de elegibilidade");
  if (c.consistency_limit !== b.consistency_limit) differences.push("Limite de consistência");
  if (!same(current.document.data.performance, reference.document.data.performance)) differences.push("Valores dos indicadores");
  if (!same(current.document.data.judgments, reference.document.data.judgments)) differences.push("Julgamentos registrados");
  return { compatible: !issues.length, issues, differences };
}

export function inconsistencyReview(snapshot) {
  const { config: c, result: r } = snapshot;
  if (!r) return "";
  const entries = [];
  r.results.forEach((profile, participant) => profile.matrices.forEach((matrix, index) => {
    if (matrix.cr <= c.consistency_limit) return;
    const layout = c.matrix_layout[index];
    const specs = c.question_specs.map((spec, question) => ({ ...spec, question })).filter((q) => q.matrix === layout.id);
    const elements = [...new Map(specs.flatMap((q) => [[q.left_id, q.left], [q.right_id, q.right]])).keys()];
    const name = c.participants[participant] || "Coletivo";
    const locked = snapshot.document.mode === "computed" && layout.kind === "alternatives";
    const rows = matrix.triads.map((triad) => {
      const ids = triad.indices.map((i) => elements[i]);
      const questions = specs.filter((q) => ids.includes(q.left_id) && ids.includes(q.right_id));
      const links = locked
        ? button("Revisar indicadores", "review-indicator", false, `data-index="${layout.indicator}"`)
        : questions.map((q) => {
          const profiles = participant < c.participants.length ? [participant] : c.participants.map((_, i) => i);
          return `<div>${esc(q.left)} / ${esc(q.right)}<div class="actions">${profiles.map((p) => button(`${esc(q.id)} · ${esc(c.participants[p])}`, "review-question", false, `data-profile="${p}" data-question="${q.question}"`)).join("")}</div></div>`;
        }).join("");
      return [questions.map((q) => esc(q.id)).join(" · "), num(triad.log_residual, 4), links];
    });
    entries.push(`<details class="source-record"><summary>${esc(name)} · ${esc(specs[0]?.group || layout.id)} · RC ${pct(matrix.cr)}</summary><p>Tríades ordenadas do maior para o menor desvio. A revisão depende do participante; nenhuma resposta será ajustada automaticamente.${locked ? " Esta matriz é calculada pelos indicadores e não aceita edição manual." : ""}</p>${table(["Comparações", "Desvio logarítmico", "Revisar"], rows)}</details>`);
  }));
  return entries.length ? card("Revisar inconsistências", "<p>Abra uma matriz para localizar os julgamentos que mais divergem entre si. Os valores pertencem à última simulação calculada.</p>" + entries.join("")) : "";
}

export function results() {
  const { config: c, result: r } = state.snapshot;
  if (!r)
    return (
      heading(
        "Resultados",
        "Conclua a coleta e calcule um cenário para visualizar o ranking.",
      ) +
      card(
        "Coleta em andamento",
        '<p class="muted">Nenhum resultado é apresentado para uma versão em rascunho.</p>' +
          button("Continuar coleta", "collect", true),
      )
    );
  const collective = r.results.at(-1),
    baseline = state.comparison || state.reference;
  const previous = baseline?.result?.results.at(-1)?.priorities;
  const compatibility = comparisonCompatibility(state.snapshot, baseline);
  const sorted = collective.priorities
    .map((p, i) => [p, i])
    .sort((a, b) => b[0] - a[0]);
  const maxCR = Math.max(
    ...r.results.flatMap((p) => p.matrices.map((m) => m.cr)),
  );
  let html = heading(
    "Dados da simulação",
    "Prioridades relativas do AHP, calculadas com os dados desta versão.",
    button("Executar outra simulação", "simulate", true),
  );
  html += `<div class="grid three spaced">${metric("Maior prioridade", esc(c.alternatives[sorted[0][1]]), pct(sorted[0][0]))}${metric("Maior razão de consistência", pct(maxCR), maxCR <= c.consistency_limit ? "Dentro do limite configurado" : "Revisão dos julgamentos necessária")}${metric("Elegibilidade", Object.keys(c.eligibility).length ? `${r.eligible.filter(Boolean).length} / ${c.alternatives.length}` : "Não avaliada", Object.keys(c.eligibility).length ? "Verificação dos limites da versão" : "Sem filtro configurado")}</div>`;
  html += warnings(r.warnings);
  html += inconsistencyReview(state.snapshot);
  html += `<div class="actions">${button("Todos os cenários", "scenarios")}${button("Arquivos e histórico", "files")}</div>`;
  html += simulationData();
  html += `<div class="grid two">${card("Ranking coletivo", bars(collective.priorities, c.alternatives))}${card(
    "Comparação com a referência",
    table(
      ["Alternativa", "Atual", "Referência", "Diferença"],
      sorted.map(([p, i]) => [
        esc(c.alternatives[i]),
        pct(p),
        previous && compatibility.compatible
          ? pct(previous[i])
          : "—",
        previous && compatibility.compatible
          ? `${p - previous[i] >= 0 ? "+" : ""}${num((p - previous[i]) * 100)} p.p.`
          : "—",
      ]),
    ) +
      (compatibility.compatible
        ? `<p class="hint">${compatibility.differences.length ? `Diferenças entre versões: ${compatibility.differences.map(esc).join("; ")}.` : "Mesma estrutura e mesmos dados de cálculo."}</p>`
        : `<div class="alert" role="status"><strong>Comparação indisponível</strong><ul>${compatibility.issues.map((issue) => `<li>${esc(issue)}</li>`).join("")}</ul></div>`) +
      `<p class="hint">${esc(baseline?.document?.name || "Sem referência")}</p><label for="compare-version" class="hint">Comparar com versão salva</label><select id="compare-version"><option value="">Referência aberta ao iniciar</option>${(
        state.bootstrap?.saved || []
      )
        .filter((d) => !d.draft)
        .map(
          (d) =>
            `<option value="${esc(d.id)}" ${state.comparison?.document.id === d.id ? "selected" : ""}>${esc(d.name)} · ${new Date(d.created_utc).toLocaleString("pt-BR")}</option>`,
        )
        .join("")}</select>`,
  )}</div>`;
  html += card(
    "Rankings individuais e elegibilidade",
    table(
      ["Alternativa", ...c.participants, "Coletivo", "Elegível"],
      sorted.map(([p, i]) => [
        esc(c.alternatives[i]),
        ...r.results.slice(0, -1).map((x) => pct(x.priorities[i])),
        pct(p),
        !Object.keys(c.eligibility).length
          ? "Sem filtro"
          : r.eligible[i]
            ? '<span class="check">Sim</span>'
            : '<span class="fail">Não</span>',
      ]),
    ),
  );
  html +=
    '<details class="secondary-section" data-section="results-1"><summary>Pesos, sensibilidades e consistência</summary>';
  html += `<div class="grid two">${card("Pesos dos critérios", bars(collective.criteria, c.criteria))}${card(
    "Pesos globais dos subcritérios",
    bars(
      collective.global,
      c.indicators.map((s) => s.name),
    ),
  )}</div>`;
  const sensitivity = r.sensitivity.criteria[state.criterion];
  if (sensitivity) {
    const indexes = sensitivity.weights
      .map((_, i) => i)
      .filter((i) => i % 10 === 0 || i === sensitivity.weights.length - 1);
    html += card(
      "Sensibilidade aos critérios",
      `<label for="criterion">Critério em variação</label><select id="criterion">${c.criteria.map((k, i) => `<option value="${i}" ${i === state.criterion ? "selected" : ""}>${esc(k)}</option>`).join("")}</select><p class="hint spaced">Os demais pesos são redistribuídos proporcionalmente. Extremos: 0% a 100%.</p>${curve(
        indexes.map((i) => sensitivity.weights[i] * 100),
        indexes.map((i) => sensitivity.priorities[i]),
        c.alternatives,
      )}${table(
        ["Intervalo do peso", "Alternativa líder"],
        sensitivity.leadership.map((s) => [
          `${pct(s.start)} a ${pct(s.end)}`,
          esc(c.alternatives[s.leader]),
        ]),
      )}<details><summary>Pontos de cruzamento entre alternativas</summary>${table(
        ["Peso", "Alternativas"],
        sensitivity.crossings.map((s) => [
          pct(s.weight),
          s.pair.map((i) => esc(c.alternatives[i])).join(" / "),
        ]),
      )}</details><details><summary>Variações relativas de ±10% e ±20%</summary>${table(
        ["Variação", "Peso", ...c.alternatives],
        sensitivity.relative.map((s) => [
          `${num((s.factor - 1) * 100, 0)}%`,
          pct(s.weight),
          ...s.priorities.map(pct),
        ]),
      )}</details>`,
    );
  }
  const indicatorGroups = [
    ...new Set(
      r.sensitivity.indicators.map((s) => `${s.indicator}|${s.alternative}`),
    ),
  ];
  if (indicatorGroups.length) {
    const selected = indicatorGroups.includes(state.indicator)
      ? state.indicator
      : indicatorGroups[0];
    const scenarios = r.sensitivity.indicators
      .filter((s) => `${s.indicator}|${s.alternative}` === selected)
      .sort((a, b) => a.value - b.value);
    const spec = c.indicators.find((s) => s.id === scenarios[0].indicator);
    html += card(
      "Sensibilidade aos indicadores",
      `<label for="indicator-sensitivity">Indicador e alternativa</label><select id="indicator-sensitivity">${indicatorGroups
        .map((key) => {
          const [id, a] = key.split("|");
          const s = c.indicators.find((s) => s.id === id);
          return `<option value="${esc(key)}" ${key === selected ? "selected" : ""}>${esc(s?.name || (id === "maintenance" ? "Manutenção" : id === "depreciation" ? "Depreciação" : id))} · ${esc(c.alternatives[a])}</option>`;
        })
        .join(
          "",
        )}</select><p class="hint spaced">Análise complementar: recalcula a matriz afetada pelos indicadores, inclusive quando a referência usa julgamentos registrados.</p>${curve(
        scenarios.map((s) => s.value),
        scenarios.map((s) => s.priorities),
        c.alternatives,
        `Valor (${spec?.unit || "BRL/ha"})`,
      )}${table(
        ["Valor", ...c.alternatives, "Inelegíveis"],
        scenarios.map((s) => [
          num(s.value, 4),
          ...s.priorities.map(pct),
          s.eligible
            .map((ok, i) => (ok ? null : esc(c.alternatives[i])))
            .filter(Boolean)
            .join(", ") || "Nenhuma",
        ]),
      )}`,
    );
  }
  html += card(
    "Influência dos participantes",
    `<details><summary>Exclusão individual e variação dos pesos</summary>${table(
      ["Cenário", ...c.alternatives],
      r.sensitivity.participants.map((s) => [
        esc(s.scenario.replace("exclude ", "Sem ")),
        ...s.priorities.map(pct),
      ]),
    )}</details>`,
  );
  html += card(
    "Consistência das matrizes",
    `<details><summary>Consultar razões de consistência por participante e grupo</summary>${table(
      ["Perfil", "Matriz", "RC", "Situação"],
      r.results.flatMap((p, i) =>
        p.matrices.map((m, j) => [
          esc(c.participants[i] || "Coletivo"),
          esc(
            c.question_specs.find((q) => q.matrix === c.matrix_layout[j]?.id)
              ?.group || j + 1,
          ),
          pct(m.cr),
          m.by_construction
            ? "Por construção"
            : m.cr <= c.consistency_limit
              ? "Dentro do limite"
              : "Revisar julgamentos",
        ]),
      ),
    )}</details>`,
  );
  return html + "</details>";
}

function simulationData() {
  const { document: d, config: c, questions, sources = [] } = state.snapshot;
  const value = (v) =>
    v == null
      ? "—"
      : typeof v === "boolean"
        ? v
          ? "Sim"
          : "Não"
        : typeof v === "number"
          ? num(v, 4)
          : esc(v);
  const indicators = table(
    ["Indicador", "Unidade", ...c.alternatives],
    c.indicators.map((s, i) => [
      esc(s.name),
      esc(s.unit),
      ...d.data.performance[i].map(value),
    ]),
  );
  const answers = c.definition.questions || [];
  const context = answers.length
    ? table(
        ["Pergunta", "Resposta"],
        answers.map((q) => [
          esc(q.label),
          value(d.data.collection_answers?.[q.id]),
        ]),
      )
    : "";
  const people = table(
    ["Participante", "Peso usado"],
    c.participants.map((name, i) => [esc(name), value(d.weights[i])]),
  );
  const comparisons = questions
    .map(
      (rows, i) =>
        `<details><summary>Respostas de ${esc(c.participants[i])}</summary>${table(
          ["Questão", "Comparação", "Escolha", "Intensidade", "Justificativa"],
          rows
            .filter(
              (r, k) =>
                d.mode === "recorded" ||
                c.question_specs[k].kind !== "alternatives",
            )
            .map((r) => [
              esc(r["Questão"]),
              `${esc(r["Opção A"])} / ${esc(r["Opção B"])}`,
              esc(r.Escolha),
              value(r.Intensidade),
              esc(r.Justificativa),
            ]),
        )}</details>`,
    )
    .join("");
  const provenance = sources.length
    ? `<details><summary>Fontes, premissas e evidências</summary>${table(
        [
          "Alternativa",
          "Indicador",
          "Classificação",
          "Fonte",
          "Premissas / observações",
          "Data de referência",
          "Evidência",
        ],
        sources.map((s) => [
          esc(c.alternatives[s.alternative]),
          esc(s.indicator),
          esc(s.classification),
          esc(s.source),
          esc(s.notes),
          esc(s.reference_date),
          esc(s.evidence),
        ]),
      )}</details>`
    : "";
  return card(
    "Dados usados nesta simulação",
    `<p><strong>${esc(d.name)}</strong> · ${new Date(d.created_utc).toLocaleString("pt-BR")}</p><p class="hint">${d.mode === "recorded" ? "Cálculo com as respostas registradas dos participantes." : "Cálculo por indicadores; as comparações de critérios e subcritérios foram mantidas."}</p><details data-section="simulation-inputs"><summary>Consultar indicadores e respostas usados no cálculo</summary>${indicators}${context}${people}${comparisons}${provenance}</details>`,
  );
}

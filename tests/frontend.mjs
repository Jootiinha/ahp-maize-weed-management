// Render the actual view modules against a real HTTP snapshot, without a browser.
import assert from "node:assert/strict";
import fs from "node:fs";
import { state, initialize } from "../web/state.js";
import { overview } from "../web/study.js";
import { collect, questionnaires } from "../web/collection.js";
import { results } from "../web/results.js";
import { simulation } from "../web/simulation.js";
import { versions } from "../web/versions.js";

const snapshot = JSON.parse(fs.readFileSync(0, "utf8"));
state.bootstrap = { saved: [], workbook_available: true };
initialize(snapshot);
const pages = Object.fromEntries(
  [
    ["study", overview],
    ["collection", collect],
    ["questions", questionnaires],
    ["results", results],
    ["simulation", simulation],
    ["versions", versions],
  ].map(([key, render]) => [key, render()]),
);
assert.match(pages.study, /Versões, arquivos e histórico/);
if (snapshot.config.definition.questions?.length)
  assert.match(pages.collection, /data-answer=/);
assert.match(pages.collection, /data-sourcefield=/);
assert.match(pages.questions, /Justificativa/);
assert.equal((pages.questions.match(/data-qfield="Escolha"/g) || []).length, 1);
state.allQuestions = true;
const allQuestions = questionnaires();
assert.equal(
  (allQuestions.match(/data-qfield="Escolha"/g) || []).length,
  snapshot.questions[0].length,
);
assert.match(allQuestions, new RegExp(snapshot.questions[0].at(-1)["Questão"]));
assert.match(pages.simulation, /data-action="calculate"/);
assert.match(pages.simulation, /data-edit="reason"/);
assert.match(pages.versions, /Histórico de alterações/);
if (snapshot.result) {
  assert.match(pages.results, /Ranking coletivo/);
  assert.match(pages.results, /data-action="simulate"/);
  assert.match(pages.results, /data-section="results-1"/);
} else {
  assert.match(pages.results, /Coleta em andamento/);
}
// A calculated snapshot and its reference must survive an independent editable draft.
const original = snapshot.questions[0][0].Justificativa;
state.edit.questions[0][0].Justificativa = "Edição independente";
assert.equal(snapshot.questions[0][0].Justificativa, original);
assert.match(questionnaires(), /Edição independente/);
console.log(
  "All views rendered; questions, sources, history and draft isolation preserved.",
);

// Even when the repository workbook exists, the UI starts from manual entry.
assert.doesNotMatch(
  pages.study,
  /Importar planilha do projeto|data-action="project"/,
);
const { newBuilder, builderDefinition } = await import("../web/builder.js");
newBuilder();
const blank = builderDefinition();
assert.equal(blank.title, "");
assert.ok(blank.participants.every((p) => p.label === ""));
assert.ok(blank.alternatives.every((a) => a.label === ""));
assert.ok(
  blank.criteria.every(
    (c) =>
      c.label === "" &&
      c.indicators.every((i) => i.label === "" && i.unit === ""),
  ),
);
assert.deepEqual(blank.questions, []);

// All scenarios includes drafts, completed simulations, pending edits and unfinished registrations.
const { scenarioList, scenarioRows } = await import("../web/study.js");
state.bootstrap = {
  studies: [
    {
      id: "pending",
      name: "Revisão futura",
      title: "Experimento",
      updated_utc: "2026-12-10",
      has_result: true,
      pending: true,
    },
    {
      id: "done",
      name: "Cenário agrícola",
      title: "Experimento",
      updated_utc: "2026-12-09",
      has_result: true,
      pending: false,
    },
    {
      id: "draft",
      name: "Coleta inicial",
      title: "Experimento",
      updated_utc: "2026-12-08",
      has_result: false,
    },
  ],
  setups: [
    { id: "setup", title: "Cadastro em andamento", updated_utc: "2026-12-07" },
  ],
  saved: [],
};
state.scenarioQuery = "";
state.scenarioFilter = "";
assert.equal((scenarioList().match(/data-scenario-id=/g) || []).length, 4);
assert.match(scenarioList(), /Todos os cenários/);
assert.match(scenarioList(), /<table class="scenario-table">/);
assert.match(scenarioList(), /<th scope="col">Atualizado em<\/th>/);
assert.equal((scenarioList().match(/data-action="delete-scenario"/g) || []).length, 4);
assert.match(scenarioList(), /aria-label="Excluir cadastro Cadastro em andamento"/);
assert.match(scenarioList(), /aria-label="Excluir cenário Cenário agrícola"/);
state.scenarioQuery = "AGRICOLA";
assert.match(scenarioRows(), /data-scenario-id="done"/);
assert.doesNotMatch(scenarioRows(), /data-scenario-id="pending"/);
state.scenarioQuery = "";
state.scenarioFilter = "pending";
assert.match(scenarioRows(), /Ver última simulação/);
assert.doesNotMatch(scenarioRows(), /data-scenario-id="done"/);
state.scenarioFilter = "simulated";
assert.match(scenarioRows(), /data-scenario-id="done"/);
state.scenarioQuery = "inexistente";
assert.match(scenarioRows(), /Nenhum cenário encontrado/);
state.scenarioQuery = "";
state.scenarioFilter = "";
// Simulation inputs come from the calculated snapshot, even when a newer draft is being edited.
if (snapshot.result) {
  initialize(snapshot);
  state.edit.performance[0][0] = 987654321;
  const rendered = results();
  assert.match(rendered, /Dados usados nesta simulação/);
  assert.doesNotMatch(rendered, /987[.,]?654[.,]?321/);
  assert.match(rendered, /Consultar indicadores e respostas usados no cálculo/);
}

// Previous simulations remain in the same listing, without duplicating the current version.
state.scenarioQuery = "";
state.scenarioFilter = "";
state.bootstrap.studies[1].latest_version_id = "latest";
state.bootstrap.saved = [
  {
    id: "latest",
    name: "Cenário agrícola",
    created_utc: "2026-12-09",
    draft: false,
  },
  {
    id: "previous",
    name: "Simulação anterior",
    created_utc: "2026-12-01",
    draft: false,
  },
];
const fullList = scenarioRows();
assert.equal((fullList.match(/data-scenario-id=/g) || []).length, 5);
assert.match(fullList, /data-id="previous"/);
assert.doesNotMatch(fullList, /data-scenario-id="version-latest"/);
assert.match(fullList, /aria-label="Excluir versão Simulação anterior"/);
state.bootstrap.studies[0].name = '<script>alert("test")</script>';
assert.doesNotMatch(scenarioRows(), /<script>/);
assert.match(scenarioRows(), /&lt;script&gt;/);

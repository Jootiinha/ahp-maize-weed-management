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

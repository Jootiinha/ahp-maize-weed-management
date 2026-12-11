import assert from "node:assert/strict";
import fs from "node:fs";
import { state, initialize } from "../web/state.js";
import { pendingItems, pendingFields, simulation } from "../web/simulation.js";
import { comparisonCompatibility, inconsistencyReview, results } from "../web/results.js";
import { historyRows, versions } from "../web/versions.js";

const { draft, recorded, computed } = JSON.parse(fs.readFileSync(0, "utf8"));
initialize(draft);
const pending = pendingItems(draft, state.edit);
assert.equal(pendingFields(draft, state.edit), 2 + 9 + 27 + 24);
assert.equal(pending.find((i) => i.kind === "context").index, 0);
assert.equal(pending.filter((i) => i.kind === "source").length, 27);
assert.ok(pending.some((i) => i.kind === "performance" && i.index === 2 && i.alternative === 2));
assert.ok(pending.some((i) => i.kind === "comparison" && i.participant === 1 && i.index === 11));
assert.match(simulation(), /data-action="pending-field"/);
state.edit.answers = { flag: false, count: 0 };
assert.equal(pendingFields(draft, state.edit), pending.length - 2);
state.edit.answers.flag = "  ";
assert.equal(pendingItems(draft, state.edit).filter((i) => i.kind === "context").length, 1);
state.edit.mode = "computed";
assert.equal(pendingItems(draft, state.edit).filter((i) => i.kind === "comparison").length, 6);
delete state.edit.provenance["A3/S3"];
assert.equal(pendingItems(draft, state.edit).filter((i) => i.key === "A3/S3").length, 3);

initialize(recorded);
assert.equal(pendingFields(recorded, state.edit), 0);
const review = inconsistencyReview(recorded);
assert.match(review, /Revisar inconsistências/);
assert.match(review, /Q01 · Q02 · Q03/);
for (const index of [0, 1, 2])
  for (const profile of [0, 1])
    assert.match(review, new RegExp(`data-profile="${profile}" data-question="${index}"`));
assert.match(review, /Coletivo/);
assert.doesNotMatch(review, /data-action="review-indicator"/);
assert.ok(recorded.result.results[0].matrices[0].cr > recorded.config.consistency_limit);
assert.deepEqual(recorded.questions[0][0].Justificativa, "Preservar justificativa");

const locked = structuredClone(computed);
// Exercise the editing guard even if a particular indicator conversion is consistent.
locked.result.results[0].matrices[1] = structuredClone(recorded.result.results[0].matrices[1]);
assert.match(inconsistencyReview(locked), /data-action="review-indicator" data-index="0"/);
assert.doesNotMatch(inconsistencyReview(locked), /data-question="3"/);

assert.equal(comparisonCompatibility(recorded, recorded).compatible, true);
assert.equal(comparisonCompatibility(recorded, draft).compatible, false);
for (const change of [
  (s) => { s.config.definition.objective = "Outro objetivo"; },
  (s) => { s.config.definition.alternatives[0].id = "Outra"; },
  (s) => { s.config.definition.criteria[0].indicators[0].unit = "Outra unidade"; },
  (s) => { s.config.indicators[0].benefit = true; },
  (s) => { s.config.question_specs[0].key = "Outra comparação"; },
]) {
  const reference = structuredClone(recorded);
  change(reference);
  assert.equal(comparisonCompatibility(recorded, reference).compatible, false);
  state.comparison = reference;
  assert.match(results(), /Comparação indisponível/);
}
const compatible = comparisonCompatibility(computed, recorded);
assert.equal(compatible.compatible, true);
assert.ok(compatible.differences.includes("Modo de cálculo"));
const weighted = structuredClone(recorded);
weighted.document.weights = [2, 4];
assert.ok(!comparisonCompatibility(weighted, recorded).differences.includes("Pesos dos participantes"));
weighted.document.weights = [3, 1];
assert.ok(comparisonCompatibility(weighted, recorded).differences.includes("Pesos dos participantes"));

const changes = [
  { field: "judgments", before: [[1]], after: [[9]] },
  { field: "collection_answers", before: { flag: false, count: 0 }, after: { flag: true, count: 1 } },
  { field: "indicator_provenance", before: { "A1/S1": { notes: "Nota anterior", evidence: "Anexo.pdf" } }, after: { "A1/S1": { notes: '<script>danger</script>\nNota nova', evidence: "Anexo.pdf" } } },
  { field: "question_reasons", before: { "0": { Q01: "Justificativa anterior" } }, after: { "0": { Q01: "Justificativa nova" } } },
  { field: "campo-futuro", before: { item: "valor anterior" }, after: null },
];
const history = historyRows(changes, recorded.config);
assert.ok(history.some((r) => r[0].includes("Participante 1") && r[0].includes("Q01")));
assert.ok(history.some((r) => r[1] === "Não" && r[2] === "Sim"));
assert.ok(history.some((r) => r[1] === "0" && r[2] === "1"));
assert.ok(history.some((r) => r[0].includes("Indicador 1") && r[2].includes("&lt;script&gt;")));
assert.ok(history.some((r) => r[2] === "Justificativa nova"));
assert.ok(history.some((r) => r[1] === "valor anterior" && r[2].includes("Ausente")));
state.snapshot = structuredClone(recorded);
state.snapshot.document.changes = changes;
const rendered = versions();
assert.match(rendered, /Valor anterior/);
assert.match(rendered, /Novo valor/);
assert.match(rendered, /Consultar registro original em JSON/);
assert.match(rendered, /Anexo.pdf/);
assert.doesNotMatch(rendered, /<script>/);
assert.match(rendered, /Backup da biblioteca/);
console.log("Pendências, compatibilidade, tríades reais e histórico preservados.");

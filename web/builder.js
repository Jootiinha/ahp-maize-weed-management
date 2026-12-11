import { state, clone } from "./state.js";
import { esc, heading, button, card } from "./ui.js";

export const builderSteps = [
  "Identificação",
  "Participantes",
  "Alternativas",
  "Critérios e indicadores",
  "Perguntas de coleta",
  "Conferir",
];
export function newBuilder(definition = null) {
  const d = definition || {
    title: "",
    participants: [{ id: "P1", label: "", weight: 1 }],
    alternatives: [
      { id: "A1", label: "" },
      { id: "A2", label: "" },
    ],
    criteria: [
      {
        id: "C1",
        label: "",
        indicators: [
          {
            id: "S1",
            label: "",
            unit: "",
            preference: "min",
            conversion: "ratio",
          },
        ],
      },
    ],
    questions: [],
  };
  state.builder = {
    ...clone(d),
    version: 1,
    id: crypto.randomUUID().replace(/^/, "study-"),
    profile: "generic",
    step: 0,
  };
  state.setup = null;
}
export function builderDefinition() {
  const d = clone(state.builder);
  delete d.step;
  if (!d.provenance) d.provenance = { required: false };
  return d;
}
const field = (label, path, value, type = "text", extra = "") =>
  `<div class="field"><label>${esc(label)}<input data-build="${path}" type="${type}" value="${esc(value)}" ${extra}></label></div>`;
const remove = (path, index) =>
  button(
    "Remover",
    "builder-remove",
    false,
    `data-list="${path}" data-index="${index}"`,
  );
export function builder() {
  if (!state.builder) newBuilder();
  const d = state.builder;
  let content = "";
  if (d.step === 0)
    content =
      field("Nome do estudo", "title", d.title) +
      field("Objetivo da decisão", "objective", d.objective || "") +
      field("Descrição", "description", d.description || "") +
      field("Responsável pelo estudo", "responsible", d.responsible || "");
  if (d.step === 1)
    content =
      d.participants
        .map(
          (p, i) =>
            `<article class="setup-item">${field("Nome do participante", `participants.${i}.label`, p.label)}${field("Peso da participação", `participants.${i}.weight`, p.weight, "number", 'min="0" step="any"')}${d.participants.length > 1 ? remove("participants", i) : ""}</article>`,
        )
        .join("") +
      button(
        "Adicionar participante",
        "builder-add",
        false,
        'data-list="participants"',
      );
  if (d.step === 2)
    content =
      d.alternatives
        .map(
          (a, i) =>
            `<article class="setup-item">${field("Nome da alternativa", `alternatives.${i}.label`, a.label)}${d.alternatives.length > 2 ? remove("alternatives", i) : ""}</article>`,
        )
        .join("") +
      (d.alternatives.length < 10
        ? button(
            "Adicionar alternativa",
            "builder-add",
            false,
            'data-list="alternatives"',
          )
        : "");
  if (d.step === 3)
    content =
      d.criteria
        .map(
          (c, i) =>
            `<article class="setup-item">${field("Nome do critério", `criteria.${i}.label`, c.label)}${c.indicators.map((s, j) => `<div class="indicator-editor">${field("Indicador ou subcritério", `criteria.${i}.indicators.${j}.label`, s.label)}${field("Unidade (ex.: R$, horas, %)", `criteria.${i}.indicators.${j}.unit`, s.unit)}<label>Preferência<select data-build="criteria.${i}.indicators.${j}.preference"><option value="min" ${s.preference === "min" ? "selected" : ""}>Menor é melhor</option><option value="max" ${s.preference === "max" ? "selected" : ""}>Maior é melhor</option></select></label><label>Tipo de escala<select data-build="criteria.${i}.indicators.${j}.conversion"><option value="ratio" ${s.conversion === "ratio" ? "selected" : ""}>Numérica positiva (razões)</option><option value="ordinal" ${s.conversion === "ordinal" ? "selected" : ""}>Ordenada (aceita zero)</option></select></label>${c.indicators.length > 1 ? remove(`criteria.${i}.indicators`, j) : ""}</div>`).join("")}${c.indicators.length < 10 ? button("Adicionar indicador", "builder-add", false, `data-list="criteria.${i}.indicators"`) : ""}${d.criteria.length > 1 ? remove("criteria", i) : ""}</article>`,
        )
        .join("") +
      (d.criteria.length < 10
        ? button(
            "Adicionar critério",
            "builder-add",
            false,
            'data-list="criteria"',
          )
        : "");
  if (d.step === 4)
    content =
      "<p>Perguntas adicionais para caracterizar o estudo. Esta etapa é opcional.</p>" +
      d.questions
        .map(
          (q, i) =>
            `<article class="setup-item">${field("Pergunta", `questions.${i}.label`, q.label)}<label>Resposta<select data-build="questions.${i}.type">${[
              ["text", "Texto"],
              ["number", "Número"],
              ["select", "Lista de opções"],
              ["boolean", "Sim ou não"],
            ]
              .map(
                ([value, label]) =>
                  `<option value="${value}" ${q.type === value ? "selected" : ""}>${label}</option>`,
              )
              .join(
                "",
              )}</select></label>${q.type === "select" ? field("Opções (separadas por ponto e vírgula)", `questions.${i}.options`, (q.options || []).join("; ")) : ""}${q.type === "number" ? field("Unidade", `questions.${i}.unit`, q.unit || "") : ""}<label class="check-field"><input type="checkbox" data-build="questions.${i}.required" ${q.required ? "checked" : ""}>Resposta obrigatória</label>${remove("questions", i)}</article>`,
        )
        .join("") +
      button(
        "Adicionar pergunta",
        "builder-add",
        false,
        'data-list="questions"',
      );
  if (d.step === 5)
    content = `<h2>${esc(d.title || "Informe o nome do estudo")}</h2><p>${esc(d.objective || "")}</p><p>${d.participants.length} participante(s) · ${d.alternatives.length} alternativas · ${d.criteria.length} critérios</p><ul>${d.criteria.map((c) => `<li><strong>${esc(c.label)}</strong>: ${c.indicators.map((s) => `${esc(s.label)} (${esc(s.unit)})`).join(", ")}</li>`).join("")}</ul><p>As comparações AHP serão geradas a partir dos critérios e indicadores cadastrados. Na coleta, registre as escolhas, intensidades e justificativas de cada participante, conforme suas respostas no Excel. Nenhuma resposta é gerada automaticamente.</p>${button("Salvar cenário e preencher dados", "builder-create", true)}`;
  return (
    heading(
      "Cadastrar cenário",
      "Cadastre a estrutura e as perguntas do seu estudo. Depois, lance as respostas de cada participante. O cadastro é salvo automaticamente.",
    ) +
    `<div class="section-tabs" role="group" aria-label="Etapas do cadastro">${builderSteps.map((label, i) => `<button data-action="builder-step" data-index="${i}" ${i === d.step ? 'aria-current="step"' : ""}>${i + 1}. ${label}</button>`).join("")}</div>` +
    card(builderSteps[d.step], content) +
    `<div class="actions">${d.step > 0 ? button("Anterior", "builder-step", false, `data-index="${d.step - 1}"`) : ""}${d.step < 5 ? button("Próxima etapa", "builder-step", true, `data-index="${d.step + 1}"`) : ""}</div>`
  );
}
export function setBuilderValue(path, value) {
  const parts = path.split(".");
  const key = parts.pop();
  const target = parts.reduce((node, part) => node[part], state.builder);
  target[key] =
    key === "options"
      ? value
          .split(";")
          .map((s) => s.trim())
          .filter(Boolean)
      : value;
}
export function changeBuilderList(path, index = null) {
  const list = path
    .split(".")
    .reduce((node, part) => node[part], state.builder);
  if (index !== null) {
    list.splice(index, 1);
    return;
  }
  const id = (prefix) => prefix + crypto.randomUUID().replaceAll("-", "");
  if (path === "participants") list.push({ id: id("P"), label: "", weight: 1 });
  else if (path === "alternatives") list.push({ id: id("A"), label: "" });
  else if (path === "criteria")
    list.push({
      id: id("C"),
      label: "",
      indicators: [
        {
          id: id("S"),
          label: "",
          unit: "",
          preference: "min",
          conversion: "ratio",
        },
      ],
    });
  else if (path === "questions")
    list.push({ id: id("F"), label: "", type: "text", required: false });
  else
    list.push({
      id: id("S"),
      label: "",
      unit: "",
      preference: "min",
      conversion: "ratio",
    });
}

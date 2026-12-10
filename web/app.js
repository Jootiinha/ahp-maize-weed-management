// HTTP actions and navigation; page rendering lives in the view modules.
import { state, clone, payload, initialize } from "./state.js";
import { $, $$, esc, num, button, needStudy } from "./ui.js";
import { api } from "./api.js";
import { overview } from "./study.js";
import { collect, questionnaires } from "./collection.js";
import { simulation } from "./simulation.js";
import { results } from "./results.js";
import { versions } from "./versions.js";
import {
  builder,
  newBuilder,
  builderDefinition,
  setBuilderValue,
  changeBuilderList,
} from "./builder.js";
import { createAutosaver } from "./autosave.js";

const titles = {
  inicio: "Estudo",
  cadastro: "Cadastrar estudo",
  coleta: "Coleta",
  questionarios: "Comparações",
  simulacao: "Simular cenário",
  resultados: "Resultados",
  versoes: "Versões e arquivos",
};
let noticeTimer;
const recoveryKey = () =>
  `ahp:recovery:${state.snapshot?.storage?.workspace_id}`;
function autoStatus(status, error = "") {
  state.autoStatus = status;
  state.autoError = error;
  state.unsaved = ["pending", "saving", "error", "conflict"].includes(status);
  updateStatus();
}
const autosaver = createAutosaver({
  getPayload: payload,
  backupKey: recoveryKey,
  save: (body) => api("autosave", body),
  onSaved: (response) => {
    state.snapshot.storage = response.storage;
  },
  onStatus: autoStatus,
});
const setupSaver = createAutosaver({
  getPayload: () => ({ payload: state.builder, setup: state.setup }),
  backupKey: () => "ahp:setup-recovery",
  save: (body) => api("setup", body),
  onSaved: (response) => {
    state.setup = response.setup;
    localStorage.setItem("ahp:last-setup", response.setup.id);
  },
  onStatus: autoStatus,
});
function recoverWorking(snapshot) {
  const raw = localStorage.getItem(recoveryKey());
  state.recovery = null;
  if (!raw) return;
  try {
    const backup = JSON.parse(raw);
    if (
      backup.document.id === snapshot.document.id &&
      backup.storage.revision === snapshot.storage.revision
    ) {
      const { document, storage, ...edit } = backup;
      initialize({ ...snapshot, edit }, false, true);
      autosaver.schedule();
    } else {
      state.recovery = backup;
      autoStatus(
        "conflict",
        "Há edições locais de outra revisão. Você pode recuperá-las em outro rascunho.",
      );
    }
  } catch {
    autoStatus("error", "A cópia de recuperação local não pôde ser lida.");
  }
}

async function action(work) {
  $("#busy").hidden = false;
  state.error = "";
  try {
    await work();
  } catch (error) {
    state.error = error.message;
    render();
    notify(error.message, true);
  } finally {
    $("#busy").hidden = true;
  }
}

function notify(message, error = false) {
  const node = $("#notice");
  clearTimeout(noticeTimer);
  node.textContent = message;
  node.className = error ? "error" : "";
  node.hidden = false;
  noticeTimer = setTimeout(
    () => {
      node.hidden = true;
    },
    error ? 12000 : 5000,
  );
}

function load(snapshot, resetReference = true, saved = false) {
  autosaver.reset();
  initialize(snapshot, resetReference, saved);
  if (snapshot.storage) {
    localStorage.setItem("ahp:last-workspace", snapshot.storage.workspace_id);
    recoverWorking(snapshot);
  }
  render();
}

function dirty() {
  state.dirty = true;
  state.error = "";
  if (state.snapshot?.storage) autosaver.schedule();
  updateStatus();
}

function updateStatus() {
  $("#work-actions").innerHTML =
    state.snapshot && page() !== "cadastro"
      ? (state.dirty || state.snapshot.document.draft
          ? button("Revisar e calcular", "simulate", true)
          : "") +
        button(
          state.dirty || state.snapshot.document.draft
            ? "Salvar rascunho"
            : "Salvar versão",
          state.dirty || state.snapshot.document.draft ? "draft" : "save",
        )
      : "";
  const node = $("#status");
  node.textContent =
    !state.snapshot && page() !== "cadastro"
      ? "Nenhum estudo aberto"
      : {
          pending: "Aguardando salvamento…",
          saving: "Salvando…",
          saved: "Salvo automaticamente",
          error: "Falha ao salvar",
          conflict: "Conflito de edição",
        }[state.autoStatus];
  node.className = `badge ${state.unsaved ? "amber" : "green"}`;
  const message = $("#save-message");
  if (message)
    message.innerHTML = state.autoError
      ? `<div class="alert error">${esc(state.autoError)} ${button("Tentar salvar novamente", "retry-save")} ${button("Baixar cópia de recuperação", "download-recovery")}${state.recovery ? button("Recuperar como outro rascunho", "recover-draft") : ""}${state.setupRecovery && page() === "cadastro" ? button("Recuperar cadastro como novo", "recover-setup") : ""}</div>`
      : "";
}

function page() {
  return titles[location.hash.slice(1)] ? location.hash.slice(1) : "inicio";
}

function go(target) {
  if (page() === target) render();
  else location.hash = target;
}

function render() {
  $$("details[data-section]").forEach((section) => {
    state.sections[section.dataset.section] = section.open;
  });
  const current = page();
  const primary =
    {
      cadastro: "inicio",
      questionarios: "coleta",
      simulacao: "resultados",
      versoes: "inicio",
    }[current] || current;
  $$(".sidebar nav a").forEach((link) => {
    const active = link.dataset.page === primary;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  $("#breadcrumb").textContent = titles[current];
  updateStatus();
  let view =
    current === "inicio"
      ? overview()
      : current === "cadastro"
        ? builder()
        : !state.snapshot
          ? needStudy()
          : {
              coleta: collect,
              questionarios: questionnaires,
              simulacao: simulation,
              resultados: results,
              versoes: versions,
            }[current]();
  if (state.snapshot && ["coleta", "questionarios"].includes(current)) {
    view =
      `<div class="section-tabs" role="group" aria-label="Etapas da coleta">
      <a href="#coleta" ${current === "coleta" ? 'aria-current="page"' : ""}>1. Dados e fontes</a>
      <a href="#questionarios" ${current === "questionarios" ? 'aria-current="page"' : ""}>2. Comparações</a>
      <a href="#simulacao">3. Revisar e calcular</a>
    </div>` + view;
  }
  $("#main").innerHTML =
    (state.error
      ? `<div role="alert" class="alert error">${esc(state.error)}</div>`
      : "") +
    (state.dirty && current !== "inicio"
      ? '<div class="alert info">Há alterações em andamento. Recalcule para atualizar os resultados ou salve um rascunho para continuar depois.</div>'
      : "") +
    view;
  $$("details[data-section]").forEach((section) => {
    section.open = Boolean(state.sections[section.dataset.section]);
  });
}

function allowReplacement() {
  if (!state.dirty && !state.unsaved) return Promise.resolve(true);
  const dialog = $("#discard-dialog");
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((resolve) => {
    $("#cancel-discard").onclick = () => dialog.close("cancel");
    $("#confirm-discard").onclick = () => dialog.close("open");
    dialog.onclose = () => resolve(dialog.returnValue === "open");
  });
}

function download(filename, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function refreshLibrary() {
  state.bootstrap = await api("bootstrap");
}
document.addEventListener("click", async (event) => {
  const btn = event.target.closest("[data-action]");
  if (!btn) return;
  const name = btn.dataset.action;
  const navigation = {
    home: "inicio",
    collect: "coleta",
    questions: "questionarios",
    simulate: "simulacao",
    results: "resultados",
  };
  if (navigation[name]) {
    go(navigation[name]);
    return;
  }
  if (name === "participant") {
    state.participant = Number(btn.dataset.index);
    autosaver.schedule();
    render();
    return;
  }
  if (
    [
      "new",
      "project",
      "open",
      "open-study",
      "open-setup",
      "duplicate-study",
    ].includes(name) &&
    !(await allowReplacement())
  )
    return;
  await action(async () => {
    if (
      ["calculate", "draft", "save", "collection", "roster"].includes(name) &&
      state.snapshot?.storage &&
      !(await autosaver.flush())
    )
      throw new Error(
        state.autoError ||
          "Não foi possível salvar a coleta. Tente novamente antes de continuar.",
      );
    if (name === "open-study") {
      load(await api(`studies/${btn.dataset.id}`), true, true);
      go("coleta");
    }
    if (name === "open-setup") {
      const setup = await api(`setups/${btn.dataset.id}`);
      state.builder = setup.payload;
      state.setup = setup.setup;
      setupSaver.reset();
      go("cadastro");
    }
    if (name === "duplicate-study") {
      newBuilder(state.snapshot.config.definition);
      setupSaver.reset();
      go("cadastro");
    }
    if (name === "builder-step") {
      state.builder.step = Number(btn.dataset.index);
      setupSaver.schedule();
      render();
    }
    if (name === "builder-add" || name === "builder-remove") {
      changeBuilderList(
        btn.dataset.list,
        name === "builder-remove" ? Number(btn.dataset.index) : null,
      );
      setupSaver.schedule();
      render();
    }
    if (name === "builder-create") {
      if (!(await setupSaver.flush()))
        throw new Error(
          state.autoError || "Não foi possível salvar o cadastro.",
        );
      const snapshot = await api("new", {
        definition: builderDefinition(),
        setup: state.setup,
      });
      setupSaver.reset();
      load(snapshot, true, true);
      await refreshLibrary();
      go("coleta");
      notify("Estudo cadastrado. Sua coleta será salva automaticamente.");
    }
    if (name === "collection-step") {
      state.collectionStep = btn.dataset.step;
      autosaver.schedule();
      render();
    }
    if (name === "context-nav") {
      state.contextIndex = Math.max(
        0,
        Math.min(
          (state.snapshot.config.definition.questions || []).length - 1,
          (state.contextIndex || 0) + Number(btn.dataset.direction),
        ),
      );
      autosaver.schedule();
      render();
    }
    if (name === "indicator-nav") {
      state.guidedIndicator = Math.max(
        0,
        Math.min(
          state.snapshot.config.indicators.length - 1,
          state.guidedIndicator + Number(btn.dataset.direction),
        ),
      );
      autosaver.schedule();
      render();
    }
    if (name === "toggle-questions") {
      state.allQuestions = !state.allQuestions;
      render();
    }
    if (name === "question-nav") {
      const rows = state.edit.questions[state.participant];
      const indices = rows
        .map((r, i) => i)
        .filter((i) => !state.group || rows[i].Grupo === state.group);
      const at = indices.indexOf(state.questionIndex);
      state.questionIndex =
        indices[
          Math.max(
            0,
            Math.min(indices.length - 1, at + Number(btn.dataset.direction)),
          )
        ] || 0;
      autosaver.schedule();
      render();
    }
    if (name === "retry-save") {
      if (page() === "cadastro") {
        setupSaver.schedule();
        await setupSaver.flush();
      } else {
        autosaver.schedule();
        await autosaver.flush();
      }
    }
    if (name === "download-recovery") {
      const raw = localStorage.getItem(
        page() === "cadastro" ? "ahp:setup-recovery" : recoveryKey(),
      );
      if (!raw) throw new Error("Nenhuma cópia local pendente.");
      download("recuperacao-coleta.json", raw, "application/json");
    }
    if (name === "recover-setup") {
      newBuilder(state.setupRecovery.payload);
      state.setupRecovery = null;
      setupSaver.reset();
      setupSaver.schedule();
      go("cadastro");
    }
    if (name === "recover-draft") {
      const raw = state.recovery;
      if (!raw) throw new Error("Nenhuma recuperação pendente.");
      const snapshot = await api("draft", {
        ...raw,
        storage: null,
        name: raw.name || raw.document.name,
      });
      localStorage.removeItem(recoveryKey());
      load(snapshot, true, true);
      go("coleta");
      await refreshLibrary();
    }

    if (name === "new") {
      newBuilder();
      setupSaver.reset();
      state.autoStatus = "saved";
      state.autoError = "";
      go("cadastro");
    }
    if (name === "project") {
      load(await api("import", { project: true }));
      go("inicio");
      notify("Planilha importada. Os dados originais foram preservados.");
    }
    if (name === "open") {
      load(await api(`scenarios/${btn.dataset.id}`), true, true);
      go("inicio");
    }
    if (name === "calculate") {
      load(await api("calculate", payload()), false, true);
      go("resultados");
      notify("Resultado calculado e versão salva no banco.");
    }
    if (name === "draft") {
      load(await api("draft", payload()), false, true);
      await refreshLibrary();
      render();
      notify("Rascunho salvo com as alterações da tela.");
    }
    if (name === "save") {
      if (state.dirty)
        throw new Error(
          "Recalcule o cenário ou salve um rascunho para incluir as alterações.",
        );
      await api("save", { document: state.snapshot.document });
      state.unsaved = false;
      await refreshLibrary();
      render();
      notify("Versão salva na biblioteca local.");
    }
    if (name === "collection") {
      const reason = $("#collection-reason").value;
      load(
        await api("collection-definition", {
          ...payload(),
          collection_reason: reason,
        }),
        false,
        true,
      );
      await refreshLibrary();
      render();
      notify(
        "Definição atualizada. Confira os campos pendentes e as regras agronômicas.",
      );
    }
    if (name === "roster") {
      const reason = $("#roster-reason").value;
      load(
        await api("participants", { ...payload(), roster_reason: reason }),
        false,
        true,
      );
      await refreshLibrary();
      render();
      notify(
        "Participantes atualizados. Novos questionários estão disponíveis.",
      );
    }
    if (name === "reference") {
      if (state.dirty)
        throw new Error(
          "Calcule ou salve o rascunho antes de trocar a referência.",
        );
      state.reference = clone(state.snapshot);
      state.comparison = null;
      notify("Esta versão é a nova referência de comparação.");
    }
    if (name === "json") {
      if (state.dirty)
        throw new Error(
          "Salve o rascunho ou recalcule antes de baixar o JSON atualizado.",
        );
      download(
        `${state.snapshot.document.id}.json`,
        JSON.stringify(state.snapshot.document, null, 2),
        "application/json",
      );
    }
    if (name === "csv") {
      if (state.dirty)
        throw new Error("Recalcule para exportar o ranking atualizado.");
      const p = state.snapshot.result.results.at(-1).priorities;
      const quote = (value) => `"${String(value).replaceAll('"', '""')}"`;
      const csv = [
        ["Alternativa", "Prioridade (%)"],
        ...p.map((v, i) => [
          state.snapshot.config.alternatives[i],
          num(v * 100, 6),
        ]),
      ]
        .map((row) => row.map(quote).join(";"))
        .join("\r\n");
      download("ranking.csv", "\ufeff" + csv, "text/csv;charset=utf-8");
    }
  });
});
$("#main").addEventListener("input", (event) => {
  const el = event.target;
  if (el.dataset.build) {
    setBuilderValue(
      el.dataset.build,
      el.type === "checkbox"
        ? el.checked
        : el.type === "number"
          ? el.value === ""
            ? null
            : Number(el.value)
          : el.value,
    );
    setupSaver.schedule();
    if (el.tagName === "SELECT") render();
    return;
  }
  if (el.dataset.sourcekey) {
    (state.edit.provenance[el.dataset.sourcekey] ||= {})[
      el.dataset.sourcefield
    ] = el.value;
    dirty();
  }
  if (el.dataset.reviewkey) {
    const review = (state.edit.documentary_reviews[el.dataset.reviewkey] ||=
      {});
    review[el.dataset.reviewfield] = el.value;
    dirty();
  }
  if (el.dataset.edit) {
    state.edit[el.dataset.edit] = el.value;
    dirty();
  }
  if (el.dataset.weight !== undefined) {
    state.edit.weights[+el.dataset.weight] =
      el.value === "" ? null : Number(el.value);
    dirty();
  }
  if (el.dataset.limit) {
    state.edit.limits[el.dataset.limit] =
      el.value === "" ? null : Number(el.value);
    dirty();
  }
  if (el.dataset.perf) {
    const [i, j] = el.dataset.perf.split(",").map(Number);
    state.edit.performance[i][j] = el.value === "" ? null : Number(el.value);
    dirty();
  }
  if (el.dataset.answer) {
    const q = state.snapshot.config.definition.questions.find(
      (q) => q.id === el.dataset.answer,
    );
    state.edit.answers[q.id] =
      el.value === ""
        ? null
        : q.type === "number"
          ? Number(el.value)
          : q.type === "boolean"
            ? el.value === "true"
            : el.value;
    dirty();
  }
  if (el.dataset.question !== undefined) {
    const row = state.edit.questions[state.participant][+el.dataset.question];
    row[el.dataset.qfield] =
      el.value === ""
        ? null
        : el.dataset.qfield === "Intensidade"
          ? Number(el.value)
          : el.value;
    if (el.dataset.qfield === "Justificativa") {
      const note = el.closest(".question-note");
      if (note) {
        $(".note-preview", note).textContent =
          row.Justificativa || "Adicionar justificativa";
        $(".note-action", note).textContent = row.Justificativa ? "Editar" : "";
      }
    }
    if (el.dataset.qfield === "Escolha") {
      const intensity = $(`#intensity-${el.dataset.question}`);
      if (el.value === "Igual") {
        row.Intensidade = 1;
        intensity.value = "1";
        intensity.disabled = true;
      } else {
        intensity.disabled = false;
        if (row.Intensidade === 1) {
          row.Intensidade = null;
          intensity.value = "";
        }
      }
    }
    const count = $("#answered");
    if (count)
      count.textContent = state.edit.questions[state.participant].filter(
        (r) => r.Escolha != null && r.Intensidade != null,
      ).length;
    dirty();
  }
});
$("#main").addEventListener("change", async (event) => {
  const el = event.target;
  if (el.id === "guided-indicator") {
    state.guidedIndicator = Number(el.value);
    autosaver.schedule();
    render();
  }
  if (el.id === "source-alternative") {
    state.sourceAlternative = Number(el.value);
    render();
  }
  if (el.id === "mode") {
    state.edit.mode = el.value;
    dirty();
    render();
  }
  if (el.id === "question-group") {
    state.group = el.value;
    autosaver.schedule();
    render();
  }
  if (el.id === "criterion") {
    state.criterion = Number(el.value);
    render();
  }
  if (el.id === "indicator-sensitivity") {
    state.indicator = el.value;
    render();
  }
  if (el.id === "compare-version") {
    await action(async () => {
      state.comparison = el.value ? await api(`scenarios/${el.value}`) : null;
      render();
    });
  }
  if (el.id === "upload" && el.files.length) {
    const file = el.files[0];
    if (!(await allowReplacement())) {
      el.value = "";
      return;
    }
    const form = new FormData();
    form.append("file", file);
    await action(async () => {
      load(await api("import", form, true));
      go("inicio");
      notify("Arquivo importado com sucesso.");
    });
  }
});
window.addEventListener("hashchange", () => {
  render();
  localStorage.setItem("ahp:last-screen", page());
  window.scrollTo(0, 0);
});
window.addEventListener("beforeunload", (event) => {
  if (autosaver.pending() || setupSaver.pending() || state.unsaved) {
    event.preventDefault();
    event.returnValue = "";
  }
});
action(async () => {
  await refreshLibrary();
  const last = localStorage.getItem("ahp:last-workspace");
  const setup = localStorage.getItem("ahp:last-setup");
  if (localStorage.getItem("ahp:last-screen") === "cadastro") {
    let recovery = null;
    try {
      recovery = JSON.parse(
        localStorage.getItem("ahp:setup-recovery") || "null",
      );
    } catch {}
    if (setup) {
      try {
        const saved = await api(`setups/${setup}`);
        state.builder = saved.payload;
        state.setup = saved.setup;
        if (recovery?.setup?.id === saved.setup.id) {
          if (recovery.setup.revision === saved.setup.revision) {
            state.builder = recovery.payload;
            setupSaver.schedule();
          } else {
            state.setupRecovery = recovery;
            autoStatus(
              "conflict",
              "Há edições locais de outra revisão do cadastro. Baixe a recuperação ou crie um cadastro a partir dela.",
            );
          }
        }
        go("cadastro");
      } catch {
        if (recovery) {
          state.builder = recovery.payload;
          state.setup = recovery.setup;
          go("cadastro");
          autoStatus(
            "error",
            "Não foi possível consultar o cadastro salvo. Suas edições locais continuam disponíveis.",
          );
        } else go("inicio");
      }
    } else if (recovery) {
      state.builder = recovery.payload;
      state.setup = recovery.setup;
      go("cadastro");
      setupSaver.schedule();
    } else go("inicio");
  } else if (last) {
    try {
      load(await api(`studies/${last}`), true, true);
    } catch {
      go("inicio");
    }
  }
  render();
});

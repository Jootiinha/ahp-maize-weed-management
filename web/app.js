// HTTP actions and navigation; page rendering lives in the view modules.
import { state, clone, payload, initialize } from "./state.js";
import { $, $$, esc, num, button, needStudy } from "./ui.js";
import { api } from "./api.js";
import { overview, scenarioList, scenarioRows, scenarioEntries } from "./study.js";
import { collect, questionnaires } from "./collection.js";
import { simulation, pendingItems } from "./simulation.js";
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
  inicio: "Cenário",
  cenarios: "Todos os cenários",
  cadastro: "Cadastrar cenário",
  coleta: "Coleta",
  questionarios: "Comparações",
  simulacao: "Executar simulação",
  resultados: "Dados da simulação",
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
    state.snapshot && !["cadastro", "cenarios"].includes(page())
      ? (state.dirty || state.snapshot.document.draft
          ? button("Executar simulação", "simulate", true)
          : "") +
        button(
          state.dirty || state.snapshot.document.draft
            ? "Salvar rascunho"
            : "Salvar versão",
          state.dirty || state.snapshot.document.draft ? "draft" : "save",
        )
      : "";
  const node = $("#status");
  node.hidden = page() === "cenarios";
  node.textContent =
    !state.snapshot && !["cadastro", "cenarios"].includes(page())
      ? "Nenhum cenário aberto"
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
      coleta: "inicio",
      questionarios: "inicio",
      resultados: "simulacao",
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
      : current === "cenarios"
        ? scenarioList()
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
    (state.dirty && !["inicio", "cadastro", "cenarios"].includes(current)
      ? state.snapshot.result
        ? '<div class="alert info">Os dados foram editados após a última simulação. Execute novamente para atualizar os resultados.</div>'
        : '<div class="alert info">Há dados em preenchimento. Complete o cenário para executar a simulação.</div>'
      : "") +
    view;
  $$("details[data-section]").forEach((section) => {
    section.open = Boolean(state.sections[section.dataset.section]);
  });
  if (state.focusTarget) {
    const target = $(state.focusTarget, $("#main"));
    if (target) {
      let parent = target.parentElement;
      while (parent) {
        if (parent.tagName === "DETAILS") parent.open = true;
        parent = parent.parentElement;
      }
      target.focus();
      target.scrollIntoView({ block: "center" });
    }
    state.focusTarget = null;
  }
}

function reviewQuestion(participant, question) {
  state.participant = participant;
  state.questionIndex = question;
  state.group = "";
  state.allQuestions = false;
  const row = state.edit.questions[participant][question];
  state.focusTarget = `#${row.Escolha != null && row.Intensidade == null ? "intensity" : "choice"}-${question}`;
  autosaver.schedule();
  go("questionarios");
}

function reviewField(item) {
  if (item.kind === "comparison") return reviewQuestion(item.participant, item.index);
  state.collectionStep = item.kind === "context" ? "context" : "indicators";
  if (item.kind === "context") {
    state.contextIndex = item.index;
    const id = state.snapshot.config.definition.questions[item.index].id;
    state.focusTarget = `#guided-answer-${CSS.escape(id)}`;
  } else {
    state.guidedIndicator = item.index;
    state.focusTarget = item.kind === "source"
      ? `[data-sourcekey="${CSS.escape(item.key)}"][data-sourcefield="${item.field}"]`
      : `[data-perf="${item.index},${item.alternative}"]`;
  }
  autosaver.schedule();
  go("coleta");
}

async function allowReplacement() {
  if (state.snapshot?.storage && autosaver.pending()) await autosaver.flush();
  if (setupSaver.pending()) await setupSaver.flush();
  if (!state.unsaved && !(state.dirty && !state.snapshot?.storage)) return true;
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

async function confirmDeletion(entry) {
  const dialog = $("#delete-dialog");
  $("#delete-title").textContent = entry.historical
    ? "Excluir versão salva?"
    : entry.kind === "setup" ? "Excluir cadastro?" : "Excluir cenário?";
  $("#delete-description").textContent = entry.historical
    ? `A versão “${entry.name}” será removida. As demais versões e cenários serão preservados.`
    : entry.kind === "setup"
      ? `O cadastro em andamento “${entry.name}” será removido.`
      : `O cenário “${entry.name}”, sua coleta e todas as versões vinculadas serão removidos, inclusive cópias abertas de suas versões.`;
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((resolve) => {
    $("#cancel-delete").onclick = () => dialog.close("cancel");
    $("#confirm-delete").onclick = () => dialog.close("delete");
    dialog.onclose = () => resolve(dialog.returnValue === "delete");
  });
}

function forgetDeleted(removed) {
  for (const wid of removed.workspaces) localStorage.removeItem(`ahp:recovery:${wid}`);
  if (removed.workspaces.includes(localStorage.getItem("ahp:last-workspace")))
    localStorage.removeItem("ahp:last-workspace");
  if (removed.setups.includes(localStorage.getItem("ahp:last-setup")))
    localStorage.removeItem("ahp:last-setup");
  try {
    const recovery = JSON.parse(localStorage.getItem("ahp:setup-recovery") || "null");
    if (removed.setups.includes(recovery?.setup?.id)) localStorage.removeItem("ahp:setup-recovery");
  } catch { /* Preserve recovery data that cannot be identified. */ }
  const deletedSnapshot = (snapshot) => snapshot && (
    removed.workspaces.includes(snapshot.storage?.workspace_id) ||
    removed.versions.includes(snapshot.document.id)
  );
  if (deletedSnapshot(state.snapshot)) {
    autosaver.reset();
    state.snapshot = null;
    state.edit = null;
    state.recovery = null;
    state.dirty = false;
    state.unsaved = false;
    autoStatus("saved");
  }
  if (deletedSnapshot(state.reference)) state.reference = null;
  if (deletedSnapshot(state.comparison)) state.comparison = null;
  if (removed.setups.includes(state.setup?.id)) {
    setupSaver.reset();
    state.setup = null;
    state.builder = null;
    state.setupRecovery = null;
    autoStatus("saved");
  }
}
document.addEventListener("click", async (event) => {
  const btn = event.target.closest("[data-action]");
  if (!btn) return;
  const name = btn.dataset.action;
  if (name === "pending-field") {
    const item = pendingItems(state.snapshot, state.edit)[Number(btn.dataset.index)];
    if (item) reviewField(item);
    return;
  }
  if (name === "review-question") {
    reviewQuestion(Number(btn.dataset.profile), Number(btn.dataset.question));
    return;
  }
  if (name === "review-indicator") {
    reviewField({ kind: "performance", index: Number(btn.dataset.index), alternative: 0 });
    return;
  }
  const deleting = name === "delete-scenario"
    ? scenarioEntries().find((entry) => entry.id === btn.dataset.id)
    : null;
  if (name === "delete-scenario" && (!deleting || !(await confirmDeletion(deleting)))) return;
  const navigation = {
    home: "inicio",
    collect: "coleta",
    questions: "questionarios",
    simulate: "simulacao",
    results: "resultados",
    scenarios: "cenarios",
    files: "versoes",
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
      "open",
      "open-study",
      "open-setup",
      "duplicate-study",
      "view-simulation",
      "run-scenario",
    ].includes(name) &&
    !(await allowReplacement())
  )
    return;
  await action(async () => {
    if (name === "backup-library") {
      if (!(await autosaver.flush()) || !(await setupSaver.flush()))
        throw new Error("Resolva o salvamento pendente antes de baixar o backup completo.");
      const backup = await api("backup");
      download(`biblioteca-ahp-${backup.created_utc.slice(0, 10)}.ahp-backup.json`, JSON.stringify(backup, null, 2), "application/json");
      notify("Backup completo da biblioteca baixado.");
      return;
    }
    if (deleting) {
      if (!(await autosaver.flush()) || !(await setupSaver.flush()))
        throw new Error("Não foi possível salvar as edições pendentes. Resolva o salvamento antes de excluir.");
      try {
        const response = await api("delete", {
          kind: deleting.historical ? "version" : deleting.kind === "setup" ? "setup" : "study",
          id: deleting.version_id || deleting.id,
          updated_utc: deleting.updated_utc,
        });
        forgetDeleted(response.deleted);
      } catch (error) {
        if (error.status === 409 || error.status === 404) await refreshLibrary();
        throw error;
      }
      await refreshLibrary();
      render();
      notify(deleting.historical ? "Versão excluída." : deleting.kind === "setup" ? "Cadastro excluído." : "Cenário excluído.");
      return;
    }
    if (
      ["calculate", "draft", "save", "collection", "roster"].includes(name) &&
      state.snapshot?.storage &&
      !(await autosaver.flush())
    )
      throw new Error(
        state.autoError ||
          "Não foi possível salvar a coleta. Tente novamente antes de continuar.",
      );
    if (["open-study", "view-simulation", "run-scenario"].includes(name)) {
      load(await api(`studies/${btn.dataset.id}`), true, true);
      go(
        name === "view-simulation"
          ? "resultados"
          : name === "run-scenario"
            ? "simulacao"
            : "inicio",
      );
    }
    if (name === "refresh-scenarios") {
      if (state.snapshot?.storage) await autosaver.flush();
      if (setupSaver.pending()) await setupSaver.flush();
      await refreshLibrary();
      render();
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
      notify("Cenário cadastrado. Seus dados serão salvos automaticamente.");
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
    if (name === "open") {
      const snapshot = await api(`scenarios/${btn.dataset.id}`);
      load(snapshot, true, true);
      go(snapshot.result ? "resultados" : "inicio");
    }
    if (name === "calculate") {
      load(await api("calculate", payload()), false, true);
      await refreshLibrary();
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
  if (el.id === "scenario-search") {
    state.scenarioQuery = el.value;
    $("#scenario-items").innerHTML = scenarioRows();
    return;
  }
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
  if (el.id === "restore-backup" && el.files.length) {
    const file = el.files[0];
    el.value = "";
    if (file.size > 32 * 1024 * 1024) {
      notify("O backup deve ter até 32 MB.", true);
      return;
    }
    const dialog = $("#restore-dialog");
    $("#restore-description").textContent = `Arquivo selecionado: ${file.name}. O backup inclui cenários, versões, respostas, fontes, cadastros e exclusões registradas.`;
    dialog.returnValue = "";
    dialog.showModal();
    const confirmed = await new Promise((resolve) => {
      $("#cancel-restore").onclick = () => dialog.close("cancel");
      $("#confirm-restore").onclick = () => dialog.close("restore");
      dialog.onclose = () => resolve(dialog.returnValue === "restore");
    });
    if (!confirmed) return;
    await action(async () => {
      if (!(await autosaver.flush()) || !(await setupSaver.flush()))
        throw new Error("Resolva o salvamento pendente antes de restaurar o backup.");
      const form = new FormData();
      form.append("file", file);
      const response = await api("restore", form, true);
      await refreshLibrary();
      render();
      const count = Object.values(response.restored).reduce((sum, n) => sum + n, 0);
      notify(count ? `Backup restaurado: ${count} registro(s) acrescentado(s).` : "Este backup já está presente na biblioteca. Nenhum registro foi alterado.");
    });
    return;
  }
  if (el.id === "scenario-status") {
    state.scenarioFilter = el.value;
    $("#scenario-items").innerHTML = scenarioRows();
    return;
  }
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
window.addEventListener("hashchange", async () => {
  if (page() === "cenarios") {
    await action(async () => {
      if (state.snapshot?.storage) await autosaver.flush();
      if (setupSaver.pending()) await setupSaver.flush();
      await refreshLibrary();
    });
  }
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
  if (page() === "cenarios") {
    render();
    return;
  }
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

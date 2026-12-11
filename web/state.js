// The editable draft and the last calculated snapshot have separate lifetimes.
export const clone = (value) => structuredClone(value);
export const state = {
  bootstrap: null,
  scenarioQuery: "",
  scenarioFilter: "",
  builder: null,
  setup: null,
  setupRecovery: null,
  collectionStep: "context",
  guidedIndicator: 0,
  questionIndex: 0,
  contextIndex: 0,
  allQuestions: false,
  autoStatus: "saved",
  autoError: "",
  recovery: null,
  sections: {},
  snapshot: null,
  edit: null,
  dirty: false,
  unsaved: false,
  participant: 0,
  group: "",
  criterion: 0,
  indicator: "",
  reference: null,
  comparison: null,
  sourceAlternative: 0,
  error: "",
  focusTarget: null,
};

export function payload() {
  return {
    document: state.snapshot.document,
    ...clone(state.edit),
    dirty: state.dirty,
    storage: clone(state.snapshot.storage),
    collection_state: {
      step: state.collectionStep,
      indicator: state.guidedIndicator,
      question: state.questionIndex,
      participant: state.participant,
      context: state.contextIndex,
    },
  };
}

export function initialize(snapshot, resetReference = true, saved = false) {
  state.snapshot = snapshot;
  const doc = snapshot.document;
  state.edit = {
    questions: clone(snapshot.questions),
    performance: clone(doc.data.performance),
    answers: clone(doc.data.collection_answers || {}),
    weights: clone(doc.weights),
    limits: clone(snapshot.config.eligibility),
    mode: doc.mode,
    name: doc.name,
    reason: "",
    provenance: Object.fromEntries(
      (snapshot.sources || []).map((r) => [
        r.key,
        Object.fromEntries(
          [
            "classification",
            "source",
            "notes",
            "reference_date",
            "evidence",
          ].map((f) => [f, r[f] || ""]),
        ),
      ]),
    ),
    documentary_reviews: clone(doc.data.documentary_reviews || {}),
  };
  if (snapshot.edit) {
    const { collection_state, dirty, ...edit } = snapshot.edit;
    Object.assign(state.edit, clone(edit));
  }
  state.dirty = Boolean(snapshot.edit && snapshot.edit.dirty !== false);
  state.unsaved = snapshot.storage ? false : !saved;
  state.autoStatus = "saved";
  state.autoError = "";
  state.participant = 0;
  state.group = "";
  state.criterion = 0;
  state.indicator = "";
  state.sourceAlternative = 0;
  const progress = snapshot.edit?.collection_state || {};
  state.collectionStep = progress.step || "context";
  state.guidedIndicator = Number(progress.indicator) || 0;
  state.questionIndex = Number(progress.question) || 0;
  state.contextIndex = Number(progress.context) || 0;
  state.participant = Number(progress.participant) || 0;
  state.error = "";
  state.focusTarget = null;
  if (resetReference) {
    state.reference = snapshot;
    state.comparison = null;
  }
}

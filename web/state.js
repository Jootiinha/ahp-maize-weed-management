// The editable draft and the last calculated snapshot have separate lifetimes.
export const clone = (value) => structuredClone(value);
export const state = {
  bootstrap: null,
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
};

export function payload() {
  return {
    document: state.snapshot.document,
    ...clone(state.edit),
    dirty: state.dirty,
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
  state.dirty = false;
  state.unsaved = !saved;
  state.participant = 0;
  state.group = "";
  state.criterion = 0;
  state.indicator = "";
  state.sourceAlternative = 0;
  state.error = "";
  if (resetReference) {
    state.reference = snapshot;
    state.comparison = null;
  }
}

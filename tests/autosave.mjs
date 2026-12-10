import test from "node:test";
import assert from "node:assert/strict";
import { createAutosaver } from "../web/autosave.js";

function memory() {
  const map = new Map();
  return {
    setItem: (k, v) => map.set(k, v),
    getItem: (k) => map.get(k),
    removeItem: (k) => map.delete(k),
  };
}
function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

test("serializes typing during an in-flight write and persists the newest value", async () => {
  const local = memory();
  let value = "first",
    revision = 0;
  const requests = [];
  const first = deferred();
  const saver = createAutosaver({
    getPayload: () => ({ value, revision }),
    backupKey: () => "draft",
    storage: local,
    delay: 60000,
    save: async (body) => {
      requests.push(body);
      if (requests.length === 1) await first.promise;
      return { revision: body.revision + 1 };
    },
    onSaved: (r) => (revision = r.revision),
    onStatus: () => {},
  });
  saver.schedule();
  const writing = saver.flush();
  value = "latest";
  saver.schedule();
  first.resolve();
  assert.equal(await writing, true);
  assert.deepEqual(requests, [
    { value: "first", revision: 0 },
    { value: "latest", revision: 1 },
  ]);
  assert.equal(revision, 2);
  assert.equal(saver.pending(), false);
  assert.equal(local.getItem("draft"), undefined);
  saver.reset();
});

test("failed HTTP save retains recovery data and a retry saves it", async () => {
  const local = memory();
  let fail = true;
  const statuses = [];
  const saver = createAutosaver({
    getPayload: () => ({ answer: "preserved" }),
    backupKey: () => "draft",
    storage: local,
    delay: 60000,
    save: async () => {
      if (fail) throw new Error("HTTP 500");
      return {};
    },
    onSaved: () => {},
    onStatus: (s) => statuses.push(s),
  });
  saver.schedule();
  assert.equal(await saver.flush(), false);
  assert.equal(saver.pending(), true);
  assert.match(local.getItem("draft"), /preserved/);
  assert.equal(statuses.at(-1), "error");
  fail = false;
  assert.equal(await saver.flush(), true);
  assert.equal(local.getItem("draft"), undefined);
  saver.reset();
});

test("409 blocks automatic overwrite and keeps the recovery copy", async () => {
  const local = memory();
  let calls = 0;
  const saver = createAutosaver({
    getPayload: () => ({ answer: "mine" }),
    backupKey: () => "draft",
    storage: local,
    delay: 60000,
    save: async () => {
      calls++;
      throw Object.assign(new Error("Conflict"), { status: 409 });
    },
    onSaved: () => assert.fail(),
    onStatus: () => {},
  });
  saver.schedule();
  assert.equal(await saver.flush(), false);
  assert.equal(await saver.flush(), false);
  assert.equal(calls, 1);
  assert.match(local.getItem("draft"), /mine/);
  saver.reset();
});

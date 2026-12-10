// Serial writes: a response never replaces edits typed while the request was in flight.
export function createAutosaver({
  getPayload,
  save,
  onSaved,
  onStatus,
  backupKey,
  delay = 650,
  storage = globalThis.localStorage,
}) {
  let timer,
    flight,
    sequence = 0,
    saved = 0,
    blocked = false,
    retries = 0;
  function backup() {
    try {
      storage?.setItem(backupKey(), JSON.stringify(getPayload()));
    } catch {
      onStatus(
        "error",
        "Não foi possível manter a cópia de recuperação neste navegador.",
      );
    }
  }
  function schedule() {
    sequence += 1;
    blocked = false;
    backup();
    onStatus("pending");
    clearTimeout(timer);
    timer = setTimeout(() => flush(), delay);
  }
  async function flush() {
    clearTimeout(timer);
    if (flight) {
      await flight;
      return blocked ? false : flush();
    }
    if (blocked) return false;
    if (saved === sequence) return true;
    const revision = sequence;
    const body = structuredClone(getPayload());
    onStatus("saving");
    flight = (async () => {
      try {
        const response = await save(body);
        onSaved(response);
        saved = revision;
        retries = 0;
        if (saved === sequence) {
          try {
            storage?.removeItem(backupKey());
          } catch {
            /* Database save succeeded. */
          }
          onStatus("saved");
        } else {
          backup();
          onStatus("pending");
        }
        return true;
      } catch (error) {
        blocked = error.status === 409;
        onStatus(blocked ? "conflict" : "error", error.message);
        if (!blocked)
          timer = setTimeout(
            () => flush(),
            Math.min(5000, 1000 * 2 ** retries++),
          );
        return false;
      } finally {
        flight = null;
      }
    })();
    const result = await flight;
    if (result && saved < sequence) return flush();
    return result;
  }
  function reset() {
    clearTimeout(timer);
    sequence = 0;
    saved = 0;
    blocked = false;
    retries = 0;
  }
  return { schedule, flush, reset, pending: () => saved !== sequence };
}

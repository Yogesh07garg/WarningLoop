import { api, hosted } from "./identity";
import { openDB } from "idb";
function openStore(name: string) {
  return openDB(name, 1, {
    upgrade(d) {
      d.createObjectStore("queue", { autoIncrement: true });
      d.createObjectStore("snapshots");
    },
  });
}
const stores = new Map<string, ReturnType<typeof openStore>>();
function database() {
  const scope = sessionStorage.getItem("drillScope") || "";
  if (hosted && !/^[a-f0-9]{64}$/.test(scope))
    throw Error("Sign in again to open private storage");
  const name = hosted ? "warningloop-drill-" + scope : "warningloop-drill";
  const connection = stores.get(name) ?? openStore(name);
  stores.set(name, connection);
  return connection;
}
export type Op = {
  role: string;
  action: string;
  version: number;
  body: string;
  id: string;
  conflict?: string;
  savedAt?: number;
  originalVersion?: number;
};
// Local profiles share the database. Erasure invalidates derived views too.
// Preserve other roles' unconfirmed actions for explicit reconciliation.
export const purgeViews = async () => (await database()).clear("snapshots");
export const purge = async (role: string) =>
  (await database()).delete("snapshots", role);
export async function snapshot(role: string) {
  const record = await (await database()).get("snapshots", role);
  if (!record?.savedAt || Date.now() - record.savedAt > 7 * 86400000) {
    await purge(role);
    return;
  }
  return record.value;
}
export const save = async (role: string, r: unknown) =>
  (await database()).put("snapshots", { value: r, savedAt: Date.now() }, role);
export const queue = async (op: Op) =>
  (await database()).add("queue", { ...op, savedAt: Date.now() });
export const discard = async (key: IDBValidKey) =>
  (await database()).delete("queue", key);
export async function pending(role: string) {
  const tx = (await database()).transaction("queue", "readwrite");
  const entries: { key: IDBValidKey; op: Op }[] = [];
  let cur = await tx.store.openCursor();
  while (cur) {
    const op = cur.value as Op;
    if (op.role === role) {
      // Preserve an explicit conflict marker without keeping expired request content.
      if (
        op.action !== "expired" &&
        Date.now() - (op.savedAt ?? 0) > 7 * 86400000
      ) {
        const marker = {
          role,
          version: op.version,
          action: "expired",
          id: "",
          body: "{}",
          conflict:
            "Expired or undated response removed. Check the server before resubmitting.",
        };
        await cur.update(marker);
        entries.push({ key: cur.key, op: marker });
      } else entries.push({ key: cur.key, op });
    }
    cur = await cur.continue();
  }
  await tx.done;
  return entries;
}
export async function sync(role: string, token: string) {
  const connection = database();
  return navigator.locks.request("warningloop-" + role, async () => {
    if (sessionStorage.getItem("drillToken") !== token) return;
    for (const { key, op } of await pending(role)) {
      if (op.conflict) break;
      const res = await fetch(api + "drills/current/" + op.action, {
        signal: AbortSignal.timeout(12000),
        method: "POST",
        headers: {
          Authorization: "Bearer " + token,
          "Content-Type": "application/json",
          "Idempotency-Key": op.id,
          "If-Match": String(op.version),
        },
        body: op.body,
      });
      if (res.ok) {
        const result = await res.json();
        // Commit the acknowledgement and its immediate successor atomically.
        // Never rebase volunteer reports or skip intervening coordinator writes.
        const tx = (await connection).transaction("queue", "readwrite");
        await tx.store.delete(key);
        if (role === "household" && result.version === op.version + 1) {
          let next = await tx.store.openCursor(
            IDBKeyRange.lowerBound(key, true),
          );
          while (next && next.value.role !== role) next = await next.continue();
          const originalVersion = op.originalVersion ?? op.version;
          if (
            next &&
            !next.value.conflict &&
            next.value.version === originalVersion &&
            ["ack", "help"].includes(next.value.action)
          ) {
            await next.update({
              ...next.value,
              originalVersion,
              version: result.version,
            });
          }
        }
        await tx.done;
        // Read the updated version on the next sync cycle.
        if (role === "household") break;
        continue;
      }
      if ([403, 409, 422].includes(res.status)) {
        const reason = (await res.json()).message || "Review required";
        await (await connection).put("queue", { ...op, conflict: reason }, key);
        break;
      }
      throw Object.assign(Error("Sync pending · " + res.status), {
        status: res.status,
      });
    }
  });
}

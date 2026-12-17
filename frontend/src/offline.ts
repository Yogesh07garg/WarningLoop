import { openDB } from "idb";
const db = openDB("warningloop-drill", 1, {
  upgrade(d) {
    d.createObjectStore("queue", { autoIncrement: true });
    d.createObjectStore("snapshots");
  },
});
export type Op = {
  role: string;
  action: string;
  version: number;
  body: string;
  id: string;
  conflict?: string;
};
export const snapshot = async (role: string) =>
  (await db).get("snapshots", role);
export const save = async (role: string, r: unknown) =>
  (await db).put("snapshots", r, role);
export const queue = async (op: Op) => (await db).add("queue", op);
export const discard = async (key: IDBValidKey) =>
  (await db).delete("queue", key);
export async function pending(role: string) {
  const tx = (await db).transaction("queue");
  const entries: { key: IDBValidKey; op: Op }[] = [];
  let cur = await tx.store.openCursor();
  while (cur) {
    if (cur.value.role === role) entries.push({ key: cur.key, op: cur.value });
    cur = await cur.continue();
  }
  return entries;
}
export async function sync(role: string, token: string) {
  return navigator.locks.request("warningloop-" + role, async () => {
    for (const { key, op } of await pending(role)) {
      if (op.conflict) break;
      const res = await fetch("/api/v1/drills/current/" + op.action, {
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
        await res.json();
        await discard(key);
        continue;
      }
      if ([403, 409, 422].includes(res.status)) {
        const reason = (await res.json()).message || "Review required";
        await (await db).put("queue", { ...op, conflict: reason }, key);
        break;
      }
      throw Error("Sync pending · " + res.status);
    }
  });
}

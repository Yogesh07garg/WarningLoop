import { useState } from "react";
type Run = {
  n: number;
  seed: number;
  mode: string;
  real: boolean;
  assigned: number;
  high_unresolved: number;
  elapsed: number;
  violations: number;
};
type Log = {
  request_id: string;
  role: string;
  created: string;
  version: number;
  data: { action: string };
};
export function Evidence({ token }: { token: string }) {
  const [runs, store] = useState<Run[]>([]),
    [logs, save] = useState<Log[]>([]),
    [error, setError] = useState(""),
    [group, choose] = useState("Delhi 1000");
  async function load() {
    try {
      const read = async (path: string) => {
        const r = await fetch("/api/v1/" + path, {
          headers: { Authorization: "Bearer " + token },
        });
        if (!r.ok) throw Error("Evidence unavailable");
        return (await r.json()).data;
      };
      const [raw, events] = await Promise.all([
        read("benchmarks/roads01"),
        read("audit"),
      ]);
      store(raw.filter((r: Run) => r.mode));
      save(events);
      setError("");
    } catch (e) {
      setError(String(e));
    }
  }
  const sample = runs.filter(
    (r) => (r.real ? "Delhi " : "Grid ") + r.n === group,
  );
  return (
    <article>
      <h2>Measured results</h2>
      <button onClick={load}>Load benchmarks and audit</button>
      <p role="alert">{error}</p>
      {runs.length > 0 && (
        <>
          <p>
            roads01 · 12 volunteers · Synthetic demand · Visits scheduled, not
            completed. Cached travel times affect comparison runtimes.
          </p>
          <select
            aria-label="Benchmark scale"
            value={group}
            onChange={(e) => choose(e.target.value)}
          >
            {["Delhi 1000", "Grid 1000", "Grid 500", "Grid 100"].map((g) => (
              <option key={g}>{g}</option>
            ))}
          </select>
          {sample.map((r) => (
            <section key={r.seed + r.mode}>
              <strong>
                {r.mode} · seed {r.seed}
              </strong>
              <progress className="block w-full" max={r.n} value={r.assigned} />
              {r.assigned} scheduled · {r.high_unresolved} unresolved with
              priority ≥50 · {r.violations} violations · {r.elapsed.toFixed(3)}{" "}
              s
            </section>
          ))}
          <details>
            <summary>Latest local actions · UTC</summary>
            {logs.map((l) => (
              <section key={l.request_id}>
                {l.created} · {l.role} · {l.data.action} · revision {l.version}
                <br />
                {l.request_id}
              </section>
            ))}
          </details>
        </>
      )}
    </article>
  );
}

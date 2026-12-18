import { Guide } from "./Guide";
import { HandHeart, CheckCircle2, ArrowUpRight, Clock3 } from "lucide-react";
import { useSpeech } from "./speech";
import { Evidence } from "./Evidence";
import { GPS, Roads, Source, Notices } from "./Tools";
import {
  purge,
  purgeViews,
  queue,
  save,
  snapshot,
  sync,
  pending,
  discard,
} from "./offline";
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Users,
  Route,
  Sliders,
  Bell,
  ChartBar,
  Snowflake,
  RadioTower,
  Home,
  Footprints,
  Volume2,
} from "lucide-react";
import "./style.css";
type Row = {
  id: number;
  node: number;
  point?: [number, number];
  ack: boolean;
  help: string[];
  fulfilled: string[];
  contact: string;
  pending: boolean;
  score: number;
  reasons: string[];
  deadline: number;
};
type State = {
  replanStatus?: string;
  role: string;
  backup?: { available: boolean };
  roads?: boolean;
  roadAsset?: boolean;
  paused?: boolean;
  started?: number;
  restriction_reason?: string;
  transit?: number[];
  summary?: {
    engine: string;
    reasons?: Record<number, string>;
    diff?: {
      id: number;
      before: [number, number] | null;
      after: [number, number] | null;
    }[];
    unassigned: number[];
    urgent_unassigned: number[];
    churn: number[];
  };
  rows: Row[];
  categories: string[];
  clock: number;
  edges?: number[][];
  segment?: number[];
  window?: number[];
  closed: boolean;
  available: boolean;
  approved: boolean;
  route: {
    id: number;
    seconds: number;
    path: number[];
    finish: number;
    worker?: number;
    geometry?: [number, number][];
    meters?: number;
  }[];
  seed: number;
  scenario?: string;
  timeline?: { minute: number; events: string[] }[];
};
import { api, callback, hosted, signIn, signOut } from "./identity";
const label = (id: number) => "Household " + String(id + 1).padStart(3, "0");
const time = (seconds: number) =>
  String(18 + Math.floor(seconds / 3600)).padStart(2, "0") +
  ":" +
  String(Math.floor(seconds / 60) % 60).padStart(2, "0");
const samTrial = import.meta.env.VITE_SAM_TRIAL === "1";
const baseWarning =
  "Synthetic drill. Severe cold wave in Lucknow. Confirm receipt or request assistance. No emergency services will be sent.";
async function request(path: string, options: RequestInit) {
  const res = await fetch(api + path, {
    signal: AbortSignal.timeout(
      path === "inbox" || path.startsWith("local/") ? 10000 : 100000,
    ),
    ...options,
  });
  const body = await res.json();
  if (!res.ok)
    throw Object.assign(Error(body.message || "Request failed"), {
      status: res.status,
    });
  return body;
}
function assignment(pair: [number, number] | null) {
  return pair ? "V" + (pair[0] + 1) + " / stop " + (pair[1] + 1) : "Off route";
}
function GridMap({ state }: { state: State }) {
  const x = (n: number) => 20 + (n % 10) * 46,
    y = (n: number) => 16 + Math.floor(n / 10) * 23;
  return (
    <figure className="schematic">
      <svg
        viewBox="0 0 454 240"
        role="img"
        aria-label="Synthetic grid. Ordered stops listed below."
      >
        {Array.from({ length: 10 }, (_, n) => (
          <path
            key={n}
            stroke="#c4d4df"
            strokeWidth="3"
            d={`M20 ${y(10 * n)}h414 M${x(n)} 16v207`}
          />
        ))}
        {state.closed && (
          <path
            stroke="#ba2b24"
            strokeWidth="6"
            strokeDasharray="5 3"
            d="M20 16h46"
          />
        )}
        {state.route.map((l) => (
          <polyline
            key={l.id}
            points={l.path.map((n) => x(n) + "," + y(n)).join(" ")}
            fill="none"
            stroke={l.worker ? "#7644ac" : "#065ea9"}
            strokeWidth="4"
          />
        ))}
        {state.rows
          .filter((r) => r.pending)
          .map((r) => (
            <circle
              key={r.id}
              cx={x(r.node)}
              cy={y(r.node)}
              r={r.help.length ? 6 : 4}
              fill={r.help.length ? "#b21e3c" : "#a65a08"}
              stroke="white"
            />
          ))}
      </svg>
      <figcaption>
        Grid schematic / shared locations overlap / amber outstanding / red
        assistance / blue V1 / purple V2
      </figcaption>
    </figure>
  );
}
const reconnect =
  "Cached app only. Reconnect to the drill server and sign in with the same role to recover saved actions. Keep site data.";
function describe(e: unknown) {
  return e instanceof TypeError || e instanceof DOMException
    ? "Cannot reach the drill server. Check the connection and try again."
    : String(e);
}
function App() {
  const [token, setToken] = useState(
      (hosted && !sessionStorage.getItem("drillScope")) ||
        !sessionStorage.getItem("drillRole") ||
        !(Number(sessionStorage.getItem("drillUntil")) > Date.now())
        ? ""
        : sessionStorage.getItem("drillToken") || "",
    ),
    [error, setError] = useState("");
  useEffect(() => {
    if (hosted)
      callback()
        .then((t) => {
          if (t) setToken(t);
        })
        .catch((e) => setError(describe(e)));
  }, []);
  useEffect(() => {
    if (!token) return;
    const timer = window.setTimeout(
      () => {
        sessionStorage.removeItem("drillToken");
        setToken("");
        setError("Session expired. " + reconnect);
      },
      Math.max(0, Number(sessionStorage.getItem("drillUntil")) - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [token]);
  async function enter(role: string) {
    const until = Date.now() + 14400000;
    if (!navigator.onLine) {
      setError("Offline. " + reconnect);
      return;
    }
    try {
      const auth = (
        await request("local/" + role, {
          method: "POST",
          headers: { "X-Drill": "synthetic" },
        })
      ).data;
      sessionStorage.setItem("drillUntil", String(until));
      sessionStorage.setItem("drillToken", auth);
      setError("");
      sessionStorage.setItem("drillRole", role);
      setToken(auth);
    } catch (e) {
      setError(describe(e));
    }
  }
  return (
    <>
      <header>
        <strong className="flex items-center gap-3">
          <RadioTower /> WarningLoop
        </strong>
        <b>{samTrial ? "SAM LOCAL · SYNTHETIC" : "DRILL · SYNTHETIC"}</b>
        {token && (
          <button
            onClick={() => {
              window.speechSynthesis?.cancel();
              void purge(sessionStorage.getItem("drillRole") || "");
              if (!hosted)
                void fetch(api + "logout", {
                  method: "POST",
                  headers: { Authorization: "Bearer " + token },
                }).catch(() =>
                  setError(
                    "Offline sign-out · remote session expires automatically",
                  ),
                );
              sessionStorage.removeItem("drillToken");
              sessionStorage.removeItem("drillUntil");
              sessionStorage.removeItem("drillRole");
              sessionStorage.removeItem("drillScope");
              setToken("");
              if (hosted) signOut();
            }}
          >
            Exit role
          </button>
        )}
      </header>
      {!token ? (
        <main className="entry">
          <div className="hero">
            <svg viewBox="0 0 450 270" aria-hidden="true">
              <circle cx="278" cy="119" r="96" fill="#183d55" />
              <circle cx="278" cy="119" r="71" fill="#215067" />
              <circle cx="278" cy="119" r="45" fill="#276678" />
              <path
                fill="#93ecdf"
                d="M0 228L125 148 180 181 276 91 450 202V270H0Z"
              />
              <path
                fill="#37778a"
                d="M0 240L125 159 180 192 276 102 450 213V270H0Z"
              />
              <path fill="#102f48" d="M0 231Q124 178 225 213T450 187V270H0Z" />
              {[90, 195, 336].map((x, i) => (
                <g
                  key={x}
                  transform={"translate(" + x + " " + [173, 191, 155][i] + ")"}
                >
                  <path d="M0 0l32 -26 32 26v47H0Z" fill="#204963" />
                  <path
                    d="M-7 3L32 -30 71 3"
                    fill="none"
                    stroke="#e6f7ff"
                    strokeWidth="7"
                  />
                  <path fill="#ffd287" d="M10 10h14v15H10zm27 0h16v37H37z" />
                </g>
              ))}
              <path
                d="M40 249Q126 202 221 247T377 218"
                stroke="#86f1df"
                strokeDasharray="6 6"
                strokeWidth="3"
                fill="none"
              />
              {Array.from({ length: 32 }, (_, i) => (
                <circle
                  key={i}
                  cx={(i * 83) % 440}
                  cy={(i * 47) % 141}
                  r={(i % 3) + 1}
                  fill="white"
                />
              ))}
            </svg>
            <small>
              <Snowflake /> Northern India · Synthetic winter exercise
            </small>
            <h1>
              Every warning.
              <br />
              <em>Every household.</em>
            </h1>
            <p>
              Receiving a warning is only the first step. Follow requests for
              help through to the next approved visit.
            </p>
          </div>
          <h2>Choose your role</h2>
          {hosted ? (
            <>
              <p>
                Hosted practice · Delhi routing requires the verified road
                asset. Source preview samples one CAP message. External delivery
                is unavailable.
              </p>
              <button
                onClick={() => signIn().catch((e) => setError(describe(e)))}
              >
                Sign in for the hosted drill
              </button>
            </>
          ) : (
            <>
              <div className="roles">
                {["coordinator", "household", "volunteer"].map((role, i) => (
                  <button key={role} onClick={() => enter(role)}>
                    {[<RadioTower />, <Home />, <Footprints />][i]}
                    <span>
                      <strong>{role}</strong>
                      {
                        [
                          "Review requests and plan visits",
                          "Read the warning and ask for help",
                          "Check approved visits and report contact",
                        ][i]
                      }
                    </span>
                    <ArrowUpRight />
                  </button>
                ))}
              </div>
              <button className="backup" onClick={() => enter("backup")}>
                Volunteer 02
              </button>{" "}
              · Backup role in a second tab
            </>
          )}
          <p>
            Cold-wave outreach · All households are synthetic. No messages or
            volunteers will be sent.
          </p>
          <p>
            {navigator.onLine
              ? "Reopening offline? Reconnect and choose the same role to recover saved actions. Keep site data."
              : reconnect}
          </p>
          <p role="alert">{error}</p>
        </main>
      ) : (
        <Dashboard token={token} />
      )}
    </>
  );
}
import { poll, awake } from "./poll";
function ResponseStatus({
  row,
  assigned,
  stale,
}: {
  row: Row;
  assigned?: boolean;
  stale: boolean;
}) {
  // A fulfilled category may be requested again. Keep both records visible.
  const states = [
    ["Warning received", row.ack ? "Confirmed" : "Unconfirmed"],
    ["Help requested", row.help.join(", ") || "None open"],
    [
      "Visit assigned",
      assigned === undefined
        ? "Not shown here"
        : assigned
          ? "Approved"
          : "No current visit",
    ],
    [
      "Help provided",
      row.fulfilled.length
        ? "Reported · " + row.fulfilled.join(", ")
        : "No report",
    ],
  ];
  return (
    <div className="response">
      <strong>
        {stale ? "Last saved response · verify after sync" : "Response status"}
      </strong>
      <dl>
        {states.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      Receipt does not confirm safety. A visit or contact alone does not confirm
      help.
    </div>
  );
}
function Dashboard({ token }: { token: string }) {
  const [s, setState] = useState<State>(),
    [version, setVersion] = useState(0),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [filter, setFilter] = useState("Outstanding"),
    [category, setCategory] = useState("Blankets"),
    [busy, setBusy] = useState(false);
  const headers = { Authorization: "Bearer " + token };

  const role = sessionStorage.getItem("drillRole") || "";
  const [items, list] = useState<Awaited<ReturnType<typeof pending>>>([]);
  const [explained, explain] = useState<number>();
  useEffect(() => {
    document.body.classList.toggle("operations", s?.role === "coordinator");
    return () => document.body.classList.remove("operations");
  }, [s?.role]);
  const [selection, selectPoint] = useState("");
  const lastPlan = useRef<string | undefined>(undefined);
  const [change, setChange] = useState("");
  const latest = useRef(0);
  const inboxTag = useRef("");
  function apply(r: { data: State; version: number }) {
    if (r.version >= latest.current) {
      latest.current = r.version;
      const data = r.data;
      if (data.role === "volunteer" || data.role === "backup") {
        const plan = data.approved
          ? data.route.map((l) => l.id + "@" + l.finish).join(",")
          : "";
        if (lastPlan.current !== undefined && plan !== lastPlan.current) {
          setChange(
            plan
              ? "Approved itinerary updated. Check your next stop and time."
              : "No active approved stops. Wait for a new assignment before starting a visit.",
          );
        }
        lastPlan.current = plan;
      }
      setState(r.data);
      setVersion(r.version);
    }
  }
  const flight = useRef<Promise<boolean> | null>(null);
  function checkInbox() {
    return (flight.current ??= loadInbox().finally(() => {
      flight.current = null;
    }));
  }
  async function refresh() {
    // A mutation queued during a read needs a subsequent synchronization.
    if (flight.current) await flight.current;
    return checkInbox();
  }
  async function loadInbox() {
    if (!sessionStorage.getItem("drillUntil")) return false;
    try {
      list(await pending(role));
      if (!navigator.onLine) throw Error("Disconnected");
      await sync(role, token);
      const r = await request("inbox", {
        headers:
          hosted && inboxTag.current
            ? { ...headers, "X-Inbox-Tag": inboxTag.current }
            : headers,
      });
      if (sessionStorage.getItem("drillToken") !== token) return false;
      if (hosted && r.storageScope !== sessionStorage.getItem("drillScope"))
        throw Object.assign(
          Error("Account assignment changed. Sign in again."),
          { status: 403 },
        );
      if (
        !r.unchanged &&
        (r.version > latest.current || (hosted && r.version === latest.current))
      ) {
        inboxTag.current = r.inboxTag || "";
        apply(r);
        await save(role, r);
      }
      list(await pending(role));
      setError("");
      return true;
    } catch (e) {
      if (
        e instanceof Error &&
        "status" in e &&
        (e.status === 401 || e.status === 403)
      ) {
        if (sessionStorage.getItem("drillToken") !== token) return false;
        sessionStorage.removeItem("drillUntil");
        setState(undefined);
        latest.current = 0;
        inboxTag.current = "";
        await purge(role);
        setError(
          "Access unavailable. " +
            e.message +
            " · Exit this role and sign in again.",
        );
        return false;
      }
      setError(
        !navigator.onLine
          ? "Offline · cached drill may be stale"
          : "Drill server unreachable or sync interrupted · cached drill may be stale. Retrying while active.",
      );
      return false;
    }
  }
  useEffect(() => {
    let stopped = false;
    let cancel = () => {};
    async function load() {
      const cached = await snapshot(role);
      list(await pending(role));
      if (stopped) return;
      if (
        cached &&
        cached.data.role === role &&
        (!hosted ||
          cached.storageScope === sessionStorage.getItem("drillScope"))
      ) {
        apply(cached);
        setError(
          navigator.onLine
            ? "Checking cached drill…"
            : "Offline · cached drill may be stale",
        );
      } else if (!navigator.onLine) setError(reconnect);
      if (!stopped)
        // SAM Local serializes all role tabs through one Lambda container.
        cancel = poll(checkInbox, samTrial ? 4500 : 2000, () =>
          setError(
            "Updates paused · interact to resume or reload after 15 minutes.",
          ),
        );
    }
    load().catch((e) => setError("Storage unavailable " + String(e)));
    const disconnected = () =>
      setError("Offline · cached drill may be stale. Reconnect to sync.");
    window.addEventListener("offline", disconnected);
    return () => {
      stopped = true;
      cancel();
      window.removeEventListener("offline", disconnected);
    };
  }, [token]);
  const [positions, showPositions] = useState<string[]>([]);
  const [planning, setPlanning] = useState("");
  async function send(
    action: string,
    target = 0,
    category = "",
    reviewed = false,
    number = 17,
    restriction?: { segment: number[]; delay: number; duration: number },
  ) {
    setBusy(true);
    setNotice("");
    try {
      const body = JSON.stringify({
        target,
        category,
        reviewed,
        number,
        ...restriction,
      });
      const id = crypto.randomUUID();
      if (["ack", "help", "Reached", "Unreached"].includes(action)) {
        await queue({ role, action, version, body, id });
        await refresh();
        setNotice(
          (await pending(role)).length
            ? "Saved on device · awaiting review or sync"
            : "Drill response synchronized",
        );
      } else {
        if (action === "plan") {
          let job = await request("jobs", {
            method: "POST",
            headers: {
              ...headers,
              "Idempotency-Key": id,
              "If-Match": String(version),
            },
          });
          setPlanning(id);
          for (
            let i = 0;
            i < 240 && ["queued", "running"].includes(job.data.status);
            i++
          ) {
            await new Promise((resolve) =>
              setTimeout(resolve, hosted ? 2000 : 500),
            );
            if (!awake()) continue;
            job = await request("jobs/" + id, { headers });
          }
          await refresh();
          setNotice("Proposal job " + job.data.status);
          return;
        }
        await request("drills/current/" + action, {
          method: "POST",
          headers: {
            ...headers,
            "Content-Type": "application/json",
            "Idempotency-Key": id,
            "If-Match": String(version),
          },
          body,
        });
        await refresh();
        setNotice("Drill updated · " + action);
      }
    } catch (e) {
      setNotice(describe(e) + " · Check state before retrying");
    } finally {
      setPlanning("");
      setBusy(false);
    }
  }

  const [section, setSection] = useState(location.hash || "#overview");
  useEffect(() => {
    const changed = () => setSection(location.hash || "#overview");
    window.addEventListener("hashchange", changed);
    return () => {
      window.removeEventListener("hashchange", changed);
      window.speechSynthesis?.cancel();
    };
  }, []);
  const [hindi, setHindi] = useState(false);
  const winterWarning = hindi
    ? "यह एक अभ्यास है। " +
      (s?.roads ? "दिल्ली" : "लखनऊ") +
      " में भीषण शीत लहर का अभ्यास। संदेश मिलने की पुष्टि करें या सहायता माँगें। कोई आपातकालीन सेवा नहीं भेजी जाएगी।"
    : s?.roads
      ? baseWarning.replace("Lucknow", "Delhi")
      : baseWarning;
  const warning =
    s?.scenario && s.scenario !== "Cold wave"
      ? hindi
        ? "यह लखनऊ में " +
          (s.scenario === "Flood" ? "बाढ़" : "लू") +
          " का अभ्यास है। संदेश मिलने की पुष्टि करें या सहायता माँगें। कोई आपातकालीन सेवा नहीं भेजी जाएगी।"
        : baseWarning.replace("Severe cold wave", s.scenario)
      : winterWarning;
  const { audio, toggle, stopAudio, message } = useSpeech(warning, hindi);
  if (!s)
    return (
      <main role={error ? "alert" : "status"}>{error || "Opening drill…"}</main>
    );
  const rows = s.rows,
    h = rows[0],
    ack = rows.filter((r) => r.ack).length,
    help = rows.filter((r) => r.help.length).length;
  const visible = rows
    .filter(
      (r) =>
        filter === "All" ||
        (filter === "Help"
          ? r.help.length
          : filter === "Unconfirmed"
            ? !r.ack
            : r.pending),
    )
    .sort(
      (a, b) =>
        Number(!!b.help.length) - Number(!!a.help.length) || b.score - a.score,
    );
  const stale = !!error || !!items.length || !navigator.onLine;
  const chosen = visible.find((r) => String(r.id) === selection) ?? visible[0];
  const jump = (name: string) => {
    setFilter(name);
    selectPoint("");
    const list = document.getElementById("outreach");
    if (list) {
      list.scrollTop = 0;
      list.focus();
      list.scrollIntoView({ block: "start" });
    }
  };
  return (
    <main className={s.role === "coordinator" ? "console" : "personal"}>
      {s.role === "coordinator" && (
        <nav aria-label="Operations">
          <strong>Operations</strong>
          {Object.entries({
            overview: "Overview",
            outreach: "Outreach",
            routes: "Routes",
            controls: "Volunteers & drill",
            source: "Official alerts",
            ...(hosted || samTrial ? {} : { results: "Benchmarks & audit" }),
          }).map(([id, title]) => (
            <a
              key={id}
              href={"#" + id}
              aria-current={section === "#" + id ? "location" : undefined}
            >
              {
                (
                  {
                    overview: <LayoutDashboard />,
                    outreach: <Users />,
                    routes: <Route />,
                    controls: <Sliders />,
                    source: <Bell />,
                    results: <ChartBar />,
                  } as Record<string, React.ReactNode>
                )[id]
              }
              {title}
            </a>
          ))}
        </nav>
      )}
      {import.meta.env.VITE_GUIDE !== "off" &&
        !new URLSearchParams(location.search).has("noGuide") && (
          <Guide
            role={s.role}
            stale={stale}
            topics={
              s.role === "coordinator"
                ? [
                    [
                      "Who needs help first?",
                      /help first|how many households|needs? (help|assistance)/i,
                      (help === 1
                        ? "1 household has an open request. "
                        : help + " households have open requests. ") +
                        (help
                          ? "First by score · " +
                            label(
                              rows
                                .filter((r) => r.help.length)
                                .sort((a, b) => b.score - a.score)[0].id,
                            )
                          : "Check unconfirmed receipts."),
                      "outreach",
                    ],
                    [
                      "Why this priority?",
                      /priorit|score|rank|why.+first/i,
                      chosen
                        ? label(chosen.id) +
                          " · " +
                          chosen.score +
                          " points · " +
                          chosen.reasons.join(", ") +
                          ". Open requests appear first."
                        : "No household in this view.",
                      "outreach",
                    ],
                    [
                      "Explain the volunteer plan",
                      /volunteer plan|current plan|explain.+route|how many stops|plan approved/i,
                      s.route.length +
                        " stops · " +
                        (s.approved
                          ? "approved for the exercise"
                          : "approval required") +
                        ". Check outstanding requests and route restrictions.",
                      "routes",
                    ],
                    [
                      "What should I do next?",
                      /do next|next step/i,
                      "Review open requests, availability and restrictions. Check the proposed visits and safety conditions before approval.",
                      "controls",
                    ],
                  ]
                : s.role === "household"
                  ? [
                      [
                        "How do I request blankets?",
                        /blanket|request help/i,
                        "Choose Blankets and press Request help. Check Open requests for confirmation.",
                        "assistance",
                      ],
                      [
                        "What does confirming receipt mean?",
                        /receipt|confirm|acknowledg|got the warning/i,
                        "It records that you received the warning. It does not establish safety or close requests.",
                        "receipt",
                      ],
                      [
                        "Can I work offline?",
                        /sync|offline|waiting|without (the )?(internet|wi-?fi)|no signal/i,
                        "Saved changes wait on this device. Reconnect in the same role and check for conflicts before resubmitting.",
                        "overview",
                      ],
                    ]
                  : [
                      [
                        "What is my next approved visit?",
                        /next (approved )?(stop|visit)|my (approved )?(visit|assignment)|where (do|should) i go next/i,
                        s.approved && h && s.route.length
                          ? label(h.id) +
                            " · modeled arrival " +
                            time(s.route[0].finish - 180) +
                            " IST. Check approval again before starting."
                          : "No approved visit is visible.",
                        "routes",
                      ],
                      [
                        "Why did my assignment change?",
                        /assignment change|blocked|road closure|rerout|route change|reassign/i,
                        "Road restrictions or availability can affect plans. The cause may be unknown. Check the latest approval with the coordinator.",
                        "routes",
                      ],
                      [
                        "How do I stop location sharing?",
                        /location|gps|sharing/i,
                        "Choose Stop GPS when active. Check the status for confirmation of removal.",
                        "location",
                      ],
                    ]
            }
          />
        )}
      <small tabIndex={-1} id="overview">
        {s.role} / {time(s.clock)} IST · DRILL CLOCK /{" "}
        {error
          ? error.startsWith("Updates paused")
            ? "Updates paused"
            : error.startsWith("Checking")
              ? "Checking connection"
              : navigator.onLine
                ? "Connection interrupted"
                : "Offline"
          : items.length
            ? "Online"
            : "Online — All changes saved"}{" "}
        {items.length > 0 &&
          " · " + items.length + " saved on this device, awaiting confirmation"}
      </small>
      <div className="banner">
        <Snowflake size={40} />
        <div>
          <h1>{s.scenario || "Severe cold wave"}</h1>
          {s.roads ? "Central Delhi" : "Lucknow, Uttar Pradesh"} · Synthetic
          scenario · Outreach by 20:00 IST
        </div>
        <aside>
          <strong>{Math.max(0, Math.ceil((7200 - s.clock) / 60))} min</strong>{" "}
          until cutoff
        </aside>
      </div>
      <p>
        Receipt does not establish safety. No verified shelter, weather
        observations or official instructions in this drill.
      </p>
      <p role="alert">{error}</p>
      {error && (
        <button onClick={() => void checkInbox()}>Retry connection</button>
      )}
      <div role="status">{busy ? "Saving drill action…" : notice}</div>
      {planning && (
        <div role="status">
          Planning a proposal{" "}
          <button
            onClick={() =>
              request("jobs/" + planning + "/cancel", {
                method: "POST",
                headers,
              }).catch(() =>
                setNotice("Cancellation failed. Check proposal status."),
              )
            }
          >
            Cancel planning
          </button>
        </div>
      )}
      {items.map(({ key, op }) => (
        <article key={String(key)}>
          Changes waiting to sync ·{" "}
          {op.action === "help"
            ? "help request"
            : op.action === "ack"
              ? "receipt"
              : op.action}{" "}
          · {JSON.parse(op.body).category} · revision {op.version}
          {op.conflict && (
            <>
              <p>
                Conflict · {op.conflict} Review the refreshed record. Discard
                this local copy before submitting a new response.
              </p>
              <button
                onClick={async () => {
                  if (confirm("Discard this unsent operation?")) {
                    await discard(key);
                    await refresh();
                    setNotice("Local operation discarded");
                  }
                }}
              >
                Discard outdated request
              </button>
            </>
          )}
        </article>
      ))}
      <fieldset
        disabled={
          busy ||
          (!!error && s.role === "coordinator") ||
          items.some((x) => x.op.conflict)
        }
      >
        {s.role === "household" ? (
          <article className="inbox">
            <h2>{label(h.id)} · Warning inbox</h2>
            {hindi && (
              <p>Unreviewed rehearsal copy · no official instructions</p>
            )}
            <p lang={hindi ? "hi" : "en"}>{warning}</p>
            <div className="audio flex flex-wrap gap-2">
              {" "}
              <select
                aria-label="Drill transcript language"
                value={hindi ? "hi" : "en"}
                onChange={(e) => {
                  stopAudio();
                  setHindi(e.target.value === "hi");
                }}
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी · drill draft</option>
              </select>
              {"speechSynthesis" in window && (
                <>
                  <button disabled={audio === "Starting…"} onClick={toggle}>
                    <Volume2 aria-hidden="true" />
                    {audio}
                  </button>
                  <button onClick={stopAudio}>Stop</button>
                  <span role="status">{message}</span>
                </>
              )}
            </div>{" "}
            <section id="assistance" tabIndex={-1} className="assistance">
              <h2>Request assistance</h2>
              <div className="choices">
                {s.categories.map((c) => (
                  <button
                    key={c}
                    aria-pressed={category === c}
                    onClick={() => setCategory(c)}
                  >
                    <HandHeart size={20} />
                    {c}
                  </button>
                ))}
              </div>
              <div className="flex flex-wrap gap-3">
                <strong>
                  {category}
                  {h.help.includes(category)
                    ? " · Request recorded"
                    : " · Selected"}
                </strong>
                {!h.help.includes(category) && (
                  <button
                    className="primary"
                    onClick={() => send("help", 0, category)}
                  >
                    Request help
                  </button>
                )}
              </div>
              <p className={h.help.length ? "open-help" : ""} role="status">
                Open requests · {h.help.join(", ") || "None"}
              </p>
              <p>Reported fulfilled · {h.fulfilled.join(", ") || "None"}</p>
            </section>
            <section id="receipt" tabIndex={-1} className="receipt">
              <h2>Did you get this warning?</h2>
              <p>Confirming receipt keeps your requests open.</p>
              {h.ack ? (
                <strong className="confirmed">
                  <CheckCircle2 />
                  Receipt confirmed
                </strong>
              ) : (
                <button className="primary" onClick={() => send("ack")}>
                  Confirm receipt
                </button>
              )}
            </section>
            <ResponseStatus row={h} stale={stale} />
          </article>
        ) : (
          <>
            {s.role === "coordinator" ? (
              <>
                <div className="counts grid grid-cols-2 md:grid-cols-3 gap-3">
                  {[
                    ["Confirmed receipts", ack + " / " + rows.length],
                    ["Households needing help", help],
                    ["Unassigned", s.summary?.unassigned.length ?? "No plan"],
                    ["Unconfirmed", rows.length - ack],
                    [
                      "Available volunteers",
                      Number(s.available) + Number(!!s.backup?.available),
                    ],
                    [
                      "Until cutoff",
                      Math.max(0, Math.ceil((7200 - s.clock) / 60)) + " min",
                    ],
                  ].map(([title, value]) => (
                    <article key={title}>
                      {title}
                      <strong key={String(value)}>{value}</strong>
                    </article>
                  ))}
                </div>
                <div className="quick">
                  <button onClick={() => jump("Help")}>
                    <HandHeart />
                    Open requests · {help}
                  </button>
                  <button onClick={() => jump("Unconfirmed")}>
                    <Clock3 />
                    Unconfirmed · {rows.length - ack}
                  </button>
                  <a href="#routes">Review routes →</a>
                </div>
                <article tabIndex={-1} id="controls" className="controls">
                  <h2>Outreach controls</h2>
                  <p>
                    Reported contact ·{" "}
                    {rows.filter((r) => r.contact === "Reached").length} /
                    Reported fulfilled ·{" "}
                    {rows.filter((r) => r.fulfilled.length).length} households
                  </p>
                  <div className="coverage">
                    <span>
                      Receipt coverage · {Math.round((ack / rows.length) * 100)}
                      %
                    </span>
                    <meter
                      aria-label="Receipt coverage"
                      value={ack}
                      max={rows.length}
                    />
                  </div>
                  <form
                    onSubmit={(event) => {
                      event.preventDefault();
                      const fields = new FormData(event.currentTarget);
                      if (
                        confirm(
                          "Replace the current drill with 500 synthetic households and a timed exercise?",
                        )
                      )
                        send(
                          "reset",
                          0,
                          String(fields.get("hazard")),
                          true,
                          Number(fields.get("seed")),
                        );
                    }}
                  >
                    <label>
                      Timed exercise
                      <select name="hazard">
                        <option>Cold wave</option>
                        <option>Flood</option>
                        <option>Heatwave</option>
                      </select>
                    </label>
                    <label>
                      Replay seed
                      <input
                        name="seed"
                        type="number"
                        min="0"
                        max="999999"
                        required
                        defaultValue={17}
                      />
                    </label>
                    <button>Start timed exercise</button>
                  </form>
                  {s.scenario && (
                    <div>
                      <p>
                        Use Advance exercise time · 5 min to step through 30
                        minutes. Synthetic receipts exclude Household 001.
                        Winter scoring is unvalidated for other hazards. No
                        provider sends.
                      </p>
                      <ol>
                        {s.timeline?.map((t) => (
                          <li key={t.minute}>
                            {t.minute} min · {t.events.join(" · ")}
                          </li>
                        ))}
                      </ol>
                    </div>
                  )}
                  {s.backup ? (
                    <p>
                      Volunteer 02 /{" "}
                      {s.backup.available ? "Available" : "Unavailable"}
                    </p>
                  ) : (
                    <button onClick={() => send("backup")}>
                      Enable volunteer 02
                    </button>
                  )}
                  {[s.available, s.backup?.available].map((active, index) =>
                    active && !error ? (
                      <button
                        key={index}
                        onClick={() =>
                          confirm(
                            "Only continue after independently confirming this volunteer stopped and returned to the previous endpoint. Withdraw approval and release their unfinished stops?",
                          ) && send("standdown", index, "origin", true)
                        }
                      >
                        Release offline volunteer 0{index + 1}
                      </button>
                    ) : null,
                  )}
                  <p>
                    Volunteer 01 · {s.available ? "Available" : "Unavailable"} ·
                    {s.roads ? "Road segment" : "Link 0–1"}{" "}
                    {s.closed ? "closed" : "open"} · Seed {s.seed}
                  </p>
                  <div className="flex gap-2 flex-wrap">
                    {!s.roadAsset && (
                      <p>Practice grid · Delhi road data unavailable.</p>
                    )}
                    {s.roadAsset && (
                      <>
                        <button
                          onClick={() =>
                            confirm(
                              "Reset current progress for the Delhi road drill?",
                            ) && send("delhi", 0, "", true)
                          }
                        >
                          Delhi road drill
                        </button>
                        <button
                          onClick={() =>
                            confirm(
                              "Replace current drill with 1,000 synthetic Delhi households?",
                            ) && send("large", 0, "", true)
                          }
                        >
                          Delhi / 1,000 households
                        </button>
                      </>
                    )}
                    <button className="primary" onClick={() => send("plan")}>
                      Plan volunteer visits
                    </button>
                    {s.edges && !s.closed && !s.window && (
                      <form
                        onSubmit={(event) => {
                          event.preventDefault();
                          const data = new FormData(event.currentTarget);
                          const edge = String(data.get("edge"))
                            .split("/")
                            .map(Number);
                          const crosses = (u: number, v: number) =>
                            (u === edge[0] && v === edge[1]) ||
                            (v === edge[0] && u === edge[1]);
                          const affected = s.route
                            .filter((leg) =>
                              leg.path.some(
                                (node, i) =>
                                  i > 0 && crosses(leg.path[i - 1], node),
                              ),
                            )
                            .map(
                              (leg) =>
                                "V" +
                                ((leg.worker ?? 0) + 1) +
                                " to " +
                                label(leg.id),
                            );
                          if (
                            !confirm(
                              "Restrict " +
                                edge.join(" / ") +
                                " in both directions for " +
                                data.get("duration") +
                                " minutes after " +
                                data.get("delay") +
                                " minutes? Reason: " +
                                data.get("reason") +
                                ". Current outbound legs affected: " +
                                (affected.join(", ") || "none identified") +
                                ". Return paths and interrupted edges will also be rechecked. Approval will be cleared.",
                            )
                          )
                            return;
                          send(
                            "schedule",
                            0,
                            String(data.get("reason")),
                            true,
                            17,
                            {
                              segment: String(data.get("edge"))
                                .split("/")
                                .map(Number),
                              delay: Number(data.get("delay")) * 60,
                              duration: Number(data.get("duration")) * 60,
                            },
                          );
                        }}
                      >
                        <label>
                          Road endpoints (both directions)
                          <input
                            required
                            list="segments"
                            name="edge"
                            pattern="[0-9]+/[0-9]+"
                            key={s.route[1]?.path.join("/") || "default"}
                            defaultValue={
                              s.route[1]?.path.length > 1
                                ? s.route[1].path.slice(0, 2).join("/")
                                : s.segment?.join("/")
                            }
                          />
                        </label>
                        <datalist id="segments">
                          {s.edges.map((edge) => (
                            <option
                              key={edge.join("/")}
                              value={edge.join("/")}
                            />
                          ))}
                        </datalist>
                        <label>
                          Starts in minutes
                          <input
                            name="delay"
                            type="number"
                            required
                            min="0"
                            step="5"
                            defaultValue="5"
                          />
                        </label>
                        <label>
                          Duration in minutes
                          <input
                            name="duration"
                            type="number"
                            required
                            min="5"
                            step="5"
                            defaultValue="10"
                          />
                        </label>
                        <label>
                          Closure reason
                          <select name="reason">
                            <option>Ice</option>
                            <option>Flooding</option>
                            <option>Access restricted</option>
                          </select>
                        </label>
                        <button>Schedule closure</button>
                      </form>
                    )}
                    {s.window && (
                      <p role="status">
                        {s.restriction_reason} {s.segment?.join(" / ")}{" "}
                        restricted at drill minutes {s.window[0] / 60} to{" "}
                        {s.window[1] / 60}. Routes update on clock advance.
                        Proposals avoid this segment until reopening.
                      </p>
                    )}
                    {(!s.roads || s.closed || s.window) && (
                      <button onClick={() => send("closure")}>
                        {s.window
                          ? "Clear restriction on"
                          : s.closed
                            ? "Reopen"
                            : "Close"}{" "}
                        {s.roads ? "road segment" : "link 0–1"}
                      </button>
                    )}
                    <button onClick={() => send("advance")}>
                      Advance exercise time · 5 min
                    </button>
                    <button
                      onClick={() => {
                        const n = prompt(
                          "Reset all drill progress? Enter a new seed to confirm.",
                          "17",
                        );
                        if (n && /^\d{1,6}$/.test(n))
                          send("reset", 0, "", true, +n);
                      }}
                    >
                      Reset grid drill
                    </button>
                  </div>
                </article>
              </>
            ) : (
              <article className="availability">
                {change && !error && <p role="status">{change}</p>}
                <a href="#location">Location controls ↓</a>
                <button disabled={!!error} onClick={() => send("availability")}>
                  Mark {s.available ? "unavailable" : "available"}
                </button>
              </article>
            )}
            <article tabIndex={-1} id="routes">
              {(s.role === "volunteer" || s.role === "backup") && h && (
                <>
                  <small>
                    {s.role === "backup" ? "Volunteer 02" : "Volunteer 01"} ·{" "}
                    {s.route.length} stops on this route ·{" "}
                    {error
                      ? "Verify approval"
                      : s.approved
                        ? "Approved visits"
                        : "Await review"}
                  </small>
                  <h2 key={h.id} className="next">
                    {error ? "Last saved visit" : "Next"} · {label(h.id)}
                  </h2>
                  <div className="visit">
                    <strong>
                      {h.help.length
                        ? "Outstanding · " + h.help.join(", ")
                        : "Receipt follow-up"}
                    </strong>
                    {s.route[0] && (
                      <div>
                        Modeled arrival · {time(s.route[0].finish - 180)} IST
                      </div>
                    )}
                    <small>
                      Reached records contact only. Assistance stays open until
                      fulfillment is recorded.
                    </small>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {s.started == null ? (
                      <button
                        disabled={!!error || !s.approved}
                        className="primary"
                        onClick={() => send("start", h.id)}
                      >
                        Start visit
                      </button>
                    ) : (
                      <>
                        <strong>In progress</strong>
                        {s.route[0]?.path.length > 1 && (
                          <button
                            disabled={!!error || !s.approved}
                            onClick={() => send("move", h.id)}
                          >
                            {s.transit
                              ? "Finish simulated edge"
                              : "Simulate edge progress"}{" "}
                            and request review
                          </button>
                        )}
                      </>
                    )}
                    {["Reached", "Unreached"].map((a) => (
                      <button key={a} onClick={() => send(a, h.id)}>
                        {a}
                      </button>
                    ))}
                  </div>
                </>
              )}
              <h2>
                {error
                  ? "Cached route · approval unverified"
                  : s.approved
                    ? "Approved exercise"
                    : "Route review"}
              </h2>
              {error && (
                <p role="alert">
                  Do not start or continue a visit. Reconnect to verify the
                  assignment. You can still record a previous contact.
                </p>
              )}
              {s.replanStatus && (
                <p role="status">
                  Previous route withdrawn · replacement {s.replanStatus}.{" "}
                  {["queued", "running"].includes(s.replanStatus)
                    ? "Wait for review before visits."
                    : "Build a fresh proposal."}
                </p>
              )}
              <p className="travel">
                3 minutes per stop · No navigation or dispatch
              </p>
              {s.roads && (
                <Roads
                  roadToken={token}
                  token={
                    !hosted && !samTrial && s.role === "coordinator"
                      ? token
                      : undefined
                  }
                  selection={selection}
                  selectPoint={selectPoint}
                  points={s.role === "coordinator" ? visible : rows}
                  lines={s.route.flatMap((l) =>
                    l.geometry
                      ? [{ path: l.geometry, worker: l.worker ?? 0 }]
                      : [],
                  )}
                />
              )}
              <details>
                <summary>How travel times are estimated</summary>
                {s.roads
                  ? "Delhi OpenStreetMap · simulated stops on connected roads · up to 20 km/h · turn restrictions unavailable"
                  : "Synthetic grid only · 90 seconds per link"}
              </details>
              {s.summary && (
                <details>
                  <summary>
                    Plan details · {s.summary.churn[0]} volunteer switches
                  </summary>
                  <p>
                    {s.summary.engine} · {s.summary.unassigned.length}{" "}
                    unassigned · {s.summary.urgent_unassigned.length} open
                    requests unassigned · {s.summary.churn[0]} volunteer
                    switches / {s.summary.churn[1]} sequence changes
                  </p>
                </details>
              )}
              {s.paused && s.role === "coordinator" && (
                <button
                  onClick={() =>
                    confirm(
                      "Confirm any interrupted volunteers returned to their original edge endpoints and release after safety review?",
                    ) && send("release", 0, "origin", true)
                  }
                >
                  Review paused commitment
                </button>
              )}
              {!s.roads && <GridMap state={s} />}
              {s.summary?.diff?.length ? (
                <details>
                  <summary>
                    Review {s.summary.diff.length} assignment changes · previous
                    → proposed
                  </summary>
                  {s.summary.diff.map((d) => (
                    <p key={d.id}>
                      {label(d.id)} / {assignment(d.before)} →{" "}
                      {assignment(d.after)}
                    </p>
                  ))}
                </details>
              ) : null}
              {!s.route.length
                ? "No current stops. Check availability and deadlines."
                : s.route.map((l, index) => (
                    <p className="leg" key={l.id + "-" + l.finish}>
                      <strong>
                        {s.role !== "coordinator" &&
                          (index === 0
                            ? "Next visit · "
                            : "Stop " + (index + 1) + " · ")}
                        V{(l.worker ?? 0) + 1} / {label(l.id)} · finish{" "}
                        {time(l.finish)}
                      </strong>{" "}
                      ·{" "}
                      {s.roads
                        ? l.meters + " m"
                        : l.path.length - 1 + " grid links"}{" "}
                      / {Math.ceil(l.seconds / 60)} min travel / arrival{" "}
                      {time(l.finish - 180)}
                    </p>
                  ))}
              {s.role === "coordinator" &&
                s.route.length > 0 &&
                !s.approved && (
                  <button
                    onClick={() =>
                      confirm(
                        "Have you reviewed the exercise route, safety and volunteer availability?",
                      ) && send("approve", 0, "", true)
                    }
                  >
                    Review and approve assignments
                  </button>
                )}
            </article>
            {s.role === "coordinator" && (
              <article
                tabIndex={-1}
                id="outreach"
                className={visible.length > 200 ? "queue large" : "queue"}
              >
                <h2>Needs your attention</h2>
                <p>
                  {visible.length} households · Open requests first, then
                  priority score
                </p>
                <select
                  aria-label="Filter households"
                  value={filter}
                  onChange={(e) => {
                    selectPoint("");
                    setFilter(e.target.value);
                  }}
                >
                  <option>Outstanding</option>
                  <option>All</option>
                  <option>Help</option>
                  <option>Unconfirmed</option>
                </select>
                {!visible.length && <p>No households match this filter.</p>}
                {visible.map((r) => (
                  <section
                    data-household={r.id}
                    id={"detail-" + r.id}
                    tabIndex={-1}
                    key={r.id}
                    className={selection === String(r.id) ? "picked" : ""}
                  >
                    {r.help.length > 0 && (
                      <span className="priority">
                        Help requested · {r.help.join(", ")}
                      </span>
                    )}
                    {visible.length > 200 && selection !== String(r.id) ? (
                      <>
                        <a
                          className="compact"
                          href={"#detail-" + r.id}
                          onClick={(event) => {
                            event.preventDefault();
                            selectPoint(String(r.id));
                            requestAnimationFrame(() =>
                              document
                                .getElementById("detail-" + r.id)
                                ?.focus(),
                            );
                          }}
                        >
                          {label(r.id) +
                            " · " +
                            (r.ack ? "Received" : "Unconfirmed") +
                            " · Due " +
                            time(r.deadline) +
                            " · Contact " +
                            r.contact +
                            " · View details"}
                        </a>
                        {s.summary?.reasons?.[r.id] && (
                          <p>Unassigned / {s.summary.reasons[r.id]}</p>
                        )}
                      </>
                    ) : (
                      <>
                        <strong>
                          {label(r.id)} · {r.ack ? "Received" : "Unconfirmed"} ·
                          Due {time(r.deadline)}
                        </strong>
                        <div>Contact · {r.contact}</div>
                        {s.roads && (
                          <button
                            className="locate"
                            onClick={() => {
                              selectPoint(String(r.id));
                              document
                                .querySelector(".road-map")
                                ?.scrollIntoView({ block: "center" });
                            }}
                          >
                            Show on map
                          </button>
                        )}
                        {s.summary?.reasons?.[r.id] && (
                          <p>Unassigned / {s.summary.reasons[r.id]}</p>
                        )}
                        <button
                          className="why"
                          aria-expanded={explained === r.id}
                          onClick={() =>
                            explain(explained === r.id ? undefined : r.id)
                          }
                        >
                          Why this priority?
                        </button>
                        {selection === String(r.id) && (
                          <ResponseStatus
                            row={r}
                            stale={stale}
                            assigned={
                              s.approved &&
                              s.route.some((leg) => leg.id === r.id)
                            }
                          />
                        )}
                        {explained === r.id && (
                          <div>
                            H-{String(r.id + 1).padStart(3, "0")} ·{" "}
                            <strong>Priority {r.score}</strong> ·{" "}
                            {r.help.length ? "Open assistance first · " : ""}
                            {r.reasons.join(" / ")}
                          </div>
                        )}
                      </>
                    )}
                    {r.help.map((c) => (
                      <button
                        key={c}
                        onClick={() =>
                          confirm(
                            "Was " +
                              c +
                              " actually reported fulfilled in this drill?",
                          ) && send("fulfill", r.id, c, true)
                        }
                      >
                        {c} · Confirm help was provided
                      </button>
                    ))}
                  </section>
                ))}
              </article>
            )}
          </>
        )}
      </fieldset>
      {s.role === "household" && <Notices token={token} version={version} />}
      {s.role === "household" && (
        <>
          <details>
            <summary>My drill data</summary>
            {hosted && (
              <p>
                Erasure removes active responses and stops outreach until reset.
                Previous storage pages, audit records and other device copies
                may remain.
              </p>
            )}
            <button
              onClick={async () => {
                try {
                  const r = await request("subject", { headers });
                  const a = document.createElement("a");
                  a.href = URL.createObjectURL(
                    new Blob([JSON.stringify(r.data, null, 2)], {
                      type: "application/json",
                    }),
                  );
                  a.download = "private-drill.json";
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
                } catch {
                  setNotice("Export unavailable");
                }
              }}
            >
              Download my private response history
            </button>
            <button
              onClick={async () => {
                try {
                  if ((await pending(role)).length) {
                    setNotice("Resolve pending changes before deletion");
                    return;
                  }
                  if (
                    !confirm(
                      "Erase response history, channel bindings and subscription? This stops outreach until a new drill.",
                    )
                  )
                    return;
                  await request("subject", {
                    method: "DELETE",
                    headers: {
                      ...headers,
                      "If-Match": String(version),
                      "X-Confirm": "erase",
                    },
                  });
                  await purgeViews();
                  location.reload();
                } catch (e) {
                  setNotice(String(e));
                }
              }}
            >
              Erase my drill responses
            </button>
          </details>
        </>
      )}
      {s.role === "coordinator" && (
        <>
          <div id="source">
            {samTrial ? (
              <p>
                Local Lambda · DynamoDB Local · simulated roles and queue.
                External alerts off.
              </p>
            ) : (
              <Source token={token} />
            )}
          </div>
          <button
            onClick={async () => {
              try {
                const r = await request("position", { headers });
                const lines = Object.entries(
                  r.data as Record<
                    string,
                    {
                      latitude_cell: number;
                      longitude_cell: number;
                      observed: number;
                      accuracy: number;
                    }
                  >,
                ).map(
                  ([name, f]) =>
                    name +
                    " approximate cell " +
                    f.latitude_cell / 100 +
                    ", " +
                    f.longitude_cell / 100 +
                    " / device accuracy " +
                    f.accuracy +
                    " m / observed " +
                    new Date(f.observed).toLocaleTimeString(),
                );
                showPositions(lines);
                if (!lines.length) setNotice("No active location shares");
                setTimeout(() => showPositions([]), 3000);
              } catch {
                setNotice("Position review unavailable");
              }
            }}
          >
            Review active approximate positions for 3 seconds
          </button>
          {positions.map((line) => (
            <p key={line}>{line}</p>
          ))}
          {!hosted && !samTrial && (
            <div id="results">
              <Evidence token={token} />
            </div>
          )}
        </>
      )}
      {(s.role === "volunteer" || s.role === "backup") && (
        <GPS
          key={h?.id ?? "inactive"}
          token={!error && s.approved && s.route.length ? token : undefined}
          version={version}
        />
      )}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

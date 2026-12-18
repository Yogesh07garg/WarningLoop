import { poll } from "./poll";
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { api } from "./identity";
import "leaflet/dist/leaflet.css";
type Pair = [number, number];
export function Roads({
  selection,
  selectPoint,
  roadToken,
  token,
  points,
  lines,
}: {
  selection: string;
  selectPoint: (id: string) => void;
  token?: string;
  points: { point?: Pair; id: number }[];
  lines: { path: Pair[]; worker: number }[];
  roadToken: string;
}) {
  const [streets, setStreets] = useState<Pair[][]>();
  useEffect(() => {
    const controller = new AbortController();
    fetch(api + "streets", {
      signal: controller.signal,
      headers: { Authorization: "Bearer " + roadToken },
    })
      .then(async (response) => {
        if (!response.ok) throw Error();
        setStreets((await response.json()).data);
      })
      .catch(() => {
        if (!controller.signal.aborted) setStreets([]);
      });
    return () => controller.abort();
  }, [roadToken]);
  const [layer, showLayer] = useState<GeoJSON.FeatureCollection>();
  const [error, showError] = useState("");
  async function toggle() {
    if (layer) {
      showLayer(undefined);
      return;
    }
    try {
      const response = await fetch("/api/v1/layers/river", {
        headers: { Authorization: "Bearer " + token },
      });
      if (!response.ok) throw Error();
      showLayer((await response.json()).data);
      showError("");
    } catch {
      showError("Verified local raster unavailable");
    }
  }
  const ref = useRef<HTMLDivElement>(null);

  const [groupNearby, setGrouping] = useState(true);
  const clustered = groupNearby && points.length >= 250 && !selection;
  const viewport = useRef<{ center: L.LatLng; zoom: number } | null>(null);
  const fit = useRef<() => void>(() => {});
  const markers = useRef(new Map<string, L.CircleMarker>());
  const view = useRef<L.Map | null>(null);
  const selected = points.find((p) => String(p.id) === selection && p.point);
  const code = (id: number) => "Household " + String(id + 1).padStart(3, "0");
  const key = JSON.stringify([
    points.map((p) => [p.id, p.point]),
    lines,
    points[0]?.point,
    streets?.length,
  ]);
  useEffect(() => {
    // A fast street response can arrive before the first household bounds.
    const map = L.map(ref.current!, {
      attributionControl: false,
      zoomSnap: 0.1,
      maxZoom: 20,
    }).setView([28.63, 77.21], 13);
    L.control
      .attribution({ prefix: false })
      .addAttribution(
        '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors · ODbL</a>',
      )
      .addTo(map);
    const group = L.featureGroup().addTo(map);
    if (layer)
      L.geoJSON(layer, {
        interactive: false,
        style: (f) => ({
          stroke: false,
          fillOpacity: 0.65,
          fillColor: ["#eee", "#92cced", "#518cdb", "#564ab4", "#29125e"][
            f?.properties.code
          ],
        }),
      }).addTo(group);
    view.current = map;
    const dots = L.layerGroup().addTo(map);
    const bounds = L.latLngBounds([]);
    for (const p of points) if (p.point) bounds.extend(p.point);
    function draw() {
      markers.current.clear();
      dots.clearLayers();
      const buckets = new Map<string, typeof points>();
      for (const p of points) {
        if (!p.point) continue;
        const pixel = map.project(p.point);
        const cell =
          clustered && map.getZoom() < 18
            ? Math.floor(pixel.x / 42) + "," + Math.floor(pixel.y / 42)
            : "point" + p.id;
        const members = buckets.get(cell) ?? [];
        members.push(p);
        buckets.set(cell, members);
      }
      for (const members of buckets.values()) {
        if (members.length > 1) {
          const center = L.latLngBounds(
            members.map((p) => p.point!),
          ).getCenter();
          const label = members.length + " households. Zoom in";
          L.marker(center, {
            title: label,
            alt: label,
            icon: L.divIcon({
              className: "household-cluster",
              iconSize: [34, 34],
              html:
                '<span style="display:grid;place-items:center;border-radius:50%;background:#813a00;color:white;width:34px;height:34px;font-weight:bold">' +
                members.length +
                "</span>",
            }),
          })
            .on("click", () =>
              map.setView(center, Math.min(18, map.getZoom() + 2)),
            )
            .addTo(dots);
          continue;
        }
        const p = members[0];
        const marker = L.circleMarker(p.point!, {
          className: "household-marker",
          radius: 3.5,
          weight: 1,
          fillColor: "#ed902c",
          color: "#9b4800",
          fillOpacity: 0.8,
        })
          .bindTooltip(code(p.id))
          .on("click", () => selectPoint(String(p.id)))
          .addTo(dots);
        markers.current.set(String(p.id), marker);
      }
    }
    lines.forEach((line) =>
      L.polyline(line.path, {
        interactive: false,
        weight: 4.5,
        opacity: 0.93,
        color: line.worker ? "#732d91" : "#064da1",
        dashArray: line.worker ? "8 5" : undefined,
        className: "route-worker-" + line.worker,
      }).addTo(group),
    );
    if (group.getBounds().isValid()) bounds.extend(group.getBounds());
    fit.current = () => {
      if (bounds.isValid())
        map.fitBounds(bounds, {
          paddingTopLeft: [12, 12],
          paddingBottomRight: [12, 26],
          maxZoom: 19,
          animate: false,
        });
      viewport.current = null;
    };
    const saved = viewport.current;
    if (saved) map.setView(saved.center, saved.zoom, { animate: false });
    else fit.current();
    map.on("moveend", () => {
      viewport.current = { center: map.getCenter(), zoom: map.getZoom() };
    });
    map.on("resize", () => {
      fit.current();
    });
    draw();
    if (clustered) map.on("zoomend", draw);
    if (streets?.length)
      L.polyline(streets, {
        className: "delhi-streets",
        interactive: false,
        color: "#a6b6bd",
        opacity: 0.9,
        weight: 1.6,
      })
        .addTo(map)
        .bringToBack();
    return () => {
      markers.current.clear();
      view.current = null;
      map.remove();
    };
  }, [key, layer, clustered]);
  useEffect(() => {
    const marker = markers.current.get(selection);
    if (!marker) {
      if (selection) selectPoint("");
      return;
    }
    view.current?.panTo(marker.getLatLng(), { animate: false });
    const row = document.querySelector<HTMLElement>(
      '[data-household="' + selection + '"]',
    );
    if (
      row &&
      row.parentElement &&
      row.parentElement.scrollHeight > row.parentElement.clientHeight
    )
      row.parentElement.scrollTop = row.offsetTop - 115;
    marker
      .setStyle({ color: "#102944", weight: 3, fillColor: "#ffe070" })
      .setRadius(9)
      .bringToFront()
      .openTooltip();
    return () => {
      marker.closeTooltip();
      if (view.current?.hasLayer(marker))
        marker
          .setStyle({ color: "#9b4800", weight: 1, fillColor: "#ed902c" })
          .setRadius(3.5);
    };
  }, [selection, key, layer, clustered]);
  return (
    <>
      <div className="map-controls">
        {points.length >= 250 && (
          <button
            aria-pressed={clustered}
            onClick={() => {
              selectPoint("");
              setGrouping(!clustered);
            }}
          >
            {clustered ? "Show individual markers" : "Group nearby households"}
          </button>
        )}
        {points.some((p) => p.point) && (
          <label>
            Locate household
            <select
              value={selected ? selection : ""}
              onChange={(e) => selectPoint(e.target.value)}
            >
              <option value="">All visible points</option>
              {points
                .filter((p) => p.point)
                .map((p) => (
                  <option key={p.id} value={p.id}>
                    {code(p.id)}
                  </option>
                ))}
            </select>
          </label>
        )}
        {token && (
          <button onClick={toggle}>
            {layer ? "Hide static flood layer" : "Review static flood layer"}
          </button>
        )}
      </div>
      {error && <p>{error}</p>}
      {layer && (
        <aside>
          <p>
            Private review / CEMS-JRC RP100 modeled river hazard / retrieved 7
            Dec 2026 / 0.000833 degree cells. Depth classes are source codes,
            not metres. Uncolored areas include nodata (255). No current flood
            or road safety information.
          </p>
          {["#92cced", "#518cdb", "#564ab4", "#29125e"].map((color, i) => (
            <span
              key={color}
              style={{ borderLeft: "14px solid " + color, padding: "0 8px" }}
            >
              Class {i + 1}
            </span>
          ))}
        </aside>
      )}
      <div
        role="region"
        aria-label="Synthetic households and proposed paths. Use arrow keys to pan and plus or minus to zoom."
        ref={ref}
        className="road-map"
      />
      <div className="legend">
        <button
          type="button"
          onClick={() => {
            selectPoint("");
            fit.current();
          }}
        >
          Fit map
        </button>
        <span>
          {streets?.length
            ? "Delhi · OSM"
            : streets
              ? "Street layer unavailable."
              : "Loading streets."}
        </span>
        <span>● Household</span>
        {clustered && <span>⑩ Group count</span>}
        <span className="v1">V1 · solid</span>
        <span className="v2">V2 · dashed</span>
        <small>Modeled routes · No live traffic</small>
      </div>
    </>
  );
}
export function GPS({ token, version }: { token?: string; version: number }) {
  const fix = useRef<GeolocationPosition | null>(null);
  const sharing = useRef(false);
  const [shared, report] = useState("");
  function revokeShare() {
    fix.current = null;
    if (sharing.current && token) {
      sharing.current = false;
      report("Stopping share. Server expiry within 30 seconds.");
      fetch(api + "position", {
        method: "DELETE",
        signal: AbortSignal.timeout(10000),
        keepalive: true,
        headers: { Authorization: "Bearer " + token },
      })
        .then((r) => {
          report(
            r.ok
              ? "Sharing stopped"
              : "Stop unconfirmed. Last share expires within 30 seconds.",
          );
        })
        .catch(() =>
          report("Stop unconfirmed. Last share expires within 30 seconds."),
        );
    }
  }
  async function share() {
    const p = fix.current;
    if (!p || !token || Date.now() - p.timestamp >= 30000) {
      report("Wait for a fresh fix");
      return;
    }
    sharing.current = true;
    try {
      const res = await fetch(api + "position", {
        signal: AbortSignal.timeout(10000),
        method: "POST",
        headers: {
          Authorization: "Bearer " + token,
          "If-Match": String(version),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          consent: true,
          latitude_cell: Math.round(p.coords.latitude * 100),
          longitude_cell: Math.round(p.coords.longitude * 100),
          accuracy: Math.ceil(p.coords.accuracy),
          observed: Math.floor(p.timestamp),
        }),
      });
      if (!sharing.current) {
        sharing.current = true;
        revokeShare();
        return;
      }
      report(
        res.ok
          ? "One approximate fix shared for up to 30 seconds."
          : "Share rejected. Check assignment, age and accuracy.",
      );
    } catch {
      if (sharing.current)
        report("Share unconfirmed. Any copy expires in 30 seconds.");
    }
  }
  const [active, set] = useState(false),
    [message, show] = useState("Off · no location shared");
  useEffect(() => {
    if (!active) return;
    let live = true;
    const stop = () => {
      live = false;
      set(false);
      show("Stopped · fix cleared");
    };
    let observed = 0;
    const age = setInterval(() => {
      if (live && observed && Date.now() - observed > 30000) {
        stop();
        show("Stale fix · location cleared after 30 seconds");
      }
    }, 1000);
    let permission: PermissionStatus | undefined;
    const revoke = () => {
      if (live && permission?.state === "denied") {
        stop();
        show("Location denied or unavailable");
      }
    };
    navigator.permissions
      ?.query({ name: "geolocation" })
      .then((status) => {
        if (live) {
          permission = status;
          permission.addEventListener("change", revoke);
          revoke();
        }
      })
      .catch(() => {
        /* watchPosition still reports permission errors */
      });
    const watch = navigator.geolocation.watchPosition(
      (p) => {
        if (!live) return;
        observed = p.timestamp;
        if (
          Date.now() - observed > 30000 ||
          !Number.isFinite(p.coords.accuracy)
        ) {
          stop();
          show("Stale or inaccurate fix cleared");
          return;
        }
        fix.current = p;
        if (live)
          show(
            "Device only · accuracy ±" +
              Math.ceil(p.coords.accuracy) +
              " m · observed " +
              new Date(p.timestamp).toLocaleTimeString(),
          );
      },
      () => {
        if (live) {
          set(false);
          show("Location denied or unavailable");
        }
      },
      { timeout: 12000, maximumAge: 0 },
    );
    document.addEventListener("visibilitychange", stop);
    return () => {
      live = false;
      revokeShare();
      clearInterval(age);
      permission?.removeEventListener("change", revoke);
      navigator.geolocation.clearWatch(watch);
      document.removeEventListener("visibilitychange", stop);
    };
  }, [active]);
  return (
    <article id="location" tabIndex={-1}>
      <h2>Foreground GPS check</h2>
      {active && token && (
        <button onClick={share}>
          Share one approximate fix (0.01 degree grid) with coordinator for up
          to 30 seconds
        </button>
      )}
      <p role="status">{shared}</p>
      <p role="status">{message}</p>
      {navigator.geolocation ? (
        <button
          onClick={() => {
            show(active ? "Stopped · fix cleared" : "Waiting for permission");
            set(!active);
          }}
        >
          {active ? "Stop GPS" : "Allow local GPS check"}
        </button>
      ) : (
        "GPS unavailable"
      )}
    </article>
  );
}
type Alert = {
  digest: string;
  state: string;
  source: string;
  sent: string;
  identifier: string;
  info: {
    matched?: number;
    unresolved_codes?: string[][];
    language: string;
    event: string;
    severity: string;
    effective: string;
    onset: string;
    expires: string;
    description: string;
    instruction: string;
    areas: { name: string }[];
  }[];
};
export function Source({ token }: { token: string }) {
  const [status, set] = useState("No feed checked in this view"),
    [records, update] = useState<Alert[]>([]);
  const [version, saveVersion] = useState(0);
  const [sample, setSample] = useState<{ digest: string; until: number }>();
  const [checking, setChecking] = useState(false);
  const [result, report] = useState("");
  async function change(action: string, digest: string) {
    if (
      !confirm(
        action === "activate"
          ? "Add this revision to matching opted-in synthetic inboxes only?"
          : "Withdraw this revision from synthetic inboxes?",
      )
    )
      return;
    try {
      const count = await noticeAction(token, version, action, digest);
      report("Changed " + count + " exercise copies. No external messages.");
    } catch {
      report("Change rejected. Check the source again.");
    }
  }
  const [now, tick] = useState(Date.now());
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 10000);
    return () => clearInterval(timer);
  }, []);
  async function check() {
    if (checking) return;
    setChecking(true);
    report("");
    set("Checking SACHET…");
    setSample(undefined);
    try {
      const r = await fetch(api + "alerts/import", {
        signal: AbortSignal.timeout(30000),
        method: "POST",
        headers: { Authorization: "Bearer " + token },
      });
      if (!r.ok) throw Error();
      const { data, version } = await r.json();
      saveVersion(version);
      if (!data.stale && data.verified)
        setSample({
          digest: data.verified,
          until: (data.attempt + 300) * 1000,
        });
      report("");
      set(
        (data.stale ? "Stale · " : "") +
          data.status +
          " · attempted " +
          new Date(data.attempt * 1000).toLocaleString(),
      );
      tick(Date.now());
      update(data.history.reverse());
      if (!data.history.length)
        report("No records returned. This does not establish safety.");
    } catch {
      setSample(undefined);
      set("Source unavailable · previous records may be stale");
    } finally {
      setChecking(false);
    }
  }
  return (
    <article>
      <h2>Official source preview</h2>
      <p>Coordinator review / synthetic inbox only / no external delivery</p>
      <button onClick={check} disabled={checking}>
        Check SACHET
      </button>
      <p role="status">{status}</p>
      {sample && now >= sample.until && (
        <p>Sample stale. Check SACHET again.</p>
      )}
      <p role="status">{result}</p>
      {records.map((a) => (
        <details key={a.identifier + a.sent}>
          <summary>
            {a.info[0]?.event || "CAP"} ·{" "}
            {a.info.some((v) => Date.parse(v.expires) <= now)
              ? "Expired / verify revision"
              : a.state}{" "}
            · {a.sent}
          </summary>
          <a href={a.source}>Original CAP</a>
          {sample &&
            sample.digest === a.digest &&
            now < sample.until &&
            a.state === "Within validity" &&
            a.info.every((v) => Date.parse(v.expires) > now) &&
            a.info.some((v) => v.matched) && (
              <button onClick={() => change("activate", a.digest)}>
                Activate exercise copy
              </button>
            )}
          {a.info.length > 0 && (
            <button onClick={() => change("cancel", a.digest)}>
              Withdraw exercise copy
            </button>
          )}
          {a.info.map((v, i) => (
            <section key={i}>
              <strong>
                {v.language} · {v.severity}
              </strong>
              <p>
                {v.areas.map((x) => x.name).join(", ") || "Area unavailable"}
              </p>
              <p>
                {v.matched == null
                  ? "Geographic match unavailable"
                  : v.matched +
                    " synthetic matches by geometry or verified code"}
                {v.unresolved_codes?.length ? (
                  <span>
                    {" "}
                    Unresolved administrative codes:{" "}
                    {v.unresolved_codes
                      .map((pair) => pair.join(" / "))
                      .join(", ")}
                  </span>
                ) : null}
              </p>
              <p>
                Effective {v.effective || a.sent} · Onset{" "}
                {v.onset || "unavailable"} · Expires {v.expires || "unknown"}
              </p>
              <p>{v.description}</p>
              <p>{v.instruction || "Instructions unavailable"}</p>
            </section>
          ))}
        </details>
      ))}
    </article>
  );
}

export async function noticeAction(
  token: string,
  version: number,
  action: string,
  digest?: string,
) {
  const response = await fetch(api + "notifications", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
      "If-Match": String(version),
    },
    body: JSON.stringify({ action, digest, reviewed: true }),
  });
  if (!response.ok)
    throw Error("Change unavailable. Refresh source and exercise.");
  return (await response.json()).data.changed as number;
}
type Notice = {
  id: number;
  source: string;
  sent: string;
  expires: number;
  status: string;
  sender: string;
  variants: {
    event: string;
    language: string;
    description: string;
    instruction: string;
  }[];
};
export function Notices({
  token,
  version,
}: {
  token: string;
  version: number;
}) {
  const [page, setPage] = useState<{
    records: Notice[];
    cursor: number | null;
    subscribed: boolean;
  }>();
  const [cursor, move] = useState<number>();
  const [warning, warn] = useState("");
  const [revision, reload] = useState(0);
  useEffect(() => {
    let active = true;
    async function read() {
      try {
        const r = await fetch(
          api + "notifications" + (cursor ? "?before=" + cursor : ""),
          { headers: { Authorization: "Bearer " + token } },
        );
        if (!r.ok) throw Error();
        const { data } = await r.json();
        if (active) {
          setPage(data);
          warn("");
        }
        return true;
      } catch {
        if (active) {
          setPage(undefined);
          warn("Source history offline or unavailable");
        }
        return false;
      }
    }
    const cancel = poll(read, 10000);
    return () => {
      active = false;
      cancel();
    };
  }, [cursor, token, revision]);
  return (
    <article>
      <h2>Source history</h2>
      <p>
        In-app exercise copies only. Separate from cold-wave receipt. No
        dispatch. Updates depend on coordinator source checks.
      </p>
      {warning && <p role="alert">{warning}</p>}
      {page && (
        <>
          <button
            onClick={async () => {
              if (
                !confirm(
                  page.subscribed
                    ? "Withdraw consent and erase this source history?"
                    : "Allow matched public alerts in this synthetic household inbox until drill reset?",
                )
              )
                return;
              try {
                await noticeAction(
                  token,
                  version,
                  page.subscribed ? "withdraw" : "subscribe",
                );
                move(undefined);
                setPage(undefined);
                reload((v) => v + 1);
              } catch {
                warn("Consent change failed. Retry after refresh.");
              }
            }}
          >
            {page.subscribed
              ? "Withdraw and erase history"
              : "Opt in to drill copies"}
          </button>
          {!page.records.length && <p>No exercise copies here.</p>}
          {page.records.map((n) => (
            <details key={n.id}>
              <summary>
                {n.status === "Active" && Date.now() >= n.expires * 1000
                  ? "Expired"
                  : n.status}{" "}
                / {n.variants[0].event} / {n.sent}
              </summary>
              <p>
                {n.sender} / expires{" "}
                {new Date(n.expires * 1000).toLocaleString()}
              </p>
              <a href={n.source}>Original CAP</a>
              {n.variants.map((v, i) => (
                <section key={i} lang={v.language}>
                  <p>{v.description}</p>
                  <p>{v.instruction}</p>
                </section>
              ))}
            </details>
          ))}
          {page.cursor && (
            <button onClick={() => move(page.cursor!)}>Older copies</button>
          )}
          {cursor && (
            <button onClick={() => move(undefined)}>Latest copies</button>
          )}
        </>
      )}
    </article>
  );
}

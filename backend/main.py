import hashlib
import json
import os
import secrets
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from threading import Lock, Timer
from typing import Annotated, Literal

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .drill import (
    RoadPlacementError,
    assigned,
    plan,
    priority,
    road_seed,
    seed,
    snapshot,
    team,
    valid,
)
from .roads import SOURCE, delhi

app = FastAPI()
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.middleware("http")
async def privacy(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or len(length) > 8 or int(length) > 65536:
            return JSONResponse({"message": "Bounded body required"}, status_code=413)
    response = await call_next(request)
    if not request.url.path.startswith("/docs"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


prefix = "/api/v1"
sessions: dict[str, tuple[str, float]] = {}
db = "warning.db"
categories = [
    "Blankets",
    "Warm clothing",
    "Heating assistance",
    "Shelter information",
    "Welfare check",
    "Other",
]


def connect(database=None):
    c = sqlite3.connect(database or db, timeout=15)
    c.executescript("""
 CREATE TABLE IF NOT EXISTS drill(id INTEGER PRIMARY KEY, version INTEGER, body TEXT);
 CREATE TABLE IF NOT EXISTS operations(actor TEXT,key TEXT,input TEXT,result TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(actor,key));
 CREATE TABLE IF NOT EXISTS bindings(token TEXT PRIMARY KEY,provider TEXT,recipient TEXT,version INTEGER,expires INTEGER,used INTEGER);
 CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY,provider TEXT,recipient TEXT,revision INTEGER,expires INTEGER,state TEXT,claimed INTEGER,external TEXT);
 CREATE TABLE IF NOT EXISTS alert_epoch(id INTEGER PRIMARY KEY,revision INTEGER);
 CREATE TABLE IF NOT EXISTS reply_actions(token TEXT PRIMARY KEY REFERENCES bindings(token) ON DELETE CASCADE, action TEXT);
 CREATE TABLE IF NOT EXISTS pending_status(recipient TEXT, external TEXT, status TEXT, expires INTEGER, PRIMARY KEY(recipient,external,status));
 CREATE TABLE IF NOT EXISTS subscriptions(epoch INTEGER,subject INTEGER,PRIMARY KEY(epoch,subject));
 CREATE TABLE IF NOT EXISTS notices(seq INTEGER PRIMARY KEY AUTOINCREMENT,epoch INTEGER,subject INTEGER,digest TEXT,reference TEXT,detail TEXT,expires REAL,status TEXT,UNIQUE(epoch,subject,digest));
 CREATE TABLE IF NOT EXISTS cap_snapshot(id INTEGER PRIMARY KEY,attempt REAL,history TEXT);
 CREATE TABLE IF NOT EXISTS planning(id TEXT PRIMARY KEY,revision INTEGER NOT NULL,status TEXT NOT NULL,attempt INTEGER NOT NULL,updated INTEGER NOT NULL);
 PRAGMA user_version=7;
 PRAGMA foreign_keys=ON;
 """)
    c.execute("INSERT OR IGNORE INTO drill VALUES(1,1,?)", (json.dumps(seed()),))
    c.execute("INSERT OR IGNORE INTO alert_epoch SELECT id,version FROM drill")
    c.execute("DELETE FROM notices WHERE expires<unixepoch()-604800")
    c.execute("DELETE FROM bindings WHERE expires<unixepoch()")
    c.execute(
        "DELETE FROM reply_actions WHERE token NOT IN (SELECT token FROM bindings)"
    )
    c.execute(
        "DELETE FROM outbox WHERE expires<unixepoch()-604800 AND state!='SENDING'"
    )
    c.execute("DELETE FROM pending_status WHERE expires<=unixepoch()")
    c.commit()
    return c


@app.exception_handler(HTTPException)
async def error(request: Request, e: HTTPException):
    return JSONResponse(
        {"code": e.status_code, "message": e.detail, "request_id": str(uuid.uuid4())},
        status_code=e.status_code,
    )


def reply(data, version):
    return {"data": data, "version": version, "request_id": str(uuid.uuid4())}


@app.get(prefix + "/health")
def health():
    return {"mode": "synthetic drill"}


@app.post(prefix + "/local/{role}")
def local(
    role: Literal["household", "coordinator", "volunteer", "backup"],
    request: Request,
    x_drill: str = Header(),
):
    if (
        os.getenv("LOCAL_DRILL") != "1"
        or x_drill != "synthetic"
        or request.client is None
        or request.client.host not in ("127.0.0.1", "testclient")
    ):
        raise HTTPException(403, "Local drill only")
    token = secrets.token_urlsafe()
    now = time.monotonic()
    for key, (_, expiry) in list(sessions.items()):
        if expiry <= now:
            sessions.pop(key, None)
    if len(sessions) >= 128:
        raise HTTPException(429, "Too many drill sessions")
    sessions[token] = (role, now + 14400)
    return reply(token, 1)


def identity(authorization):
    role = (
        sessions.get(authorization.removeprefix("Bearer "))
        if authorization.startswith("Bearer ")
        else None
    )
    if not role or role[1] <= time.monotonic() or os.getenv("LOCAL_DRILL") != "1":
        raise HTTPException(401, "Re-enter the drill")
    return role[0]


@app.post(prefix + "/logout")
def logout(authorization: str = Header("")):
    clear_fix(identity(authorization))
    sessions.pop(authorization.removeprefix("Bearer "), None)
    return reply({"closed": True}, 1)


@app.get(prefix + "/inbox")
def inbox(authorization: str = Header("")):
    role = identity(authorization)
    with closing(connect()) as c:
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
    return scoped(json.loads(body), role, v)


@app.get(prefix + "/streets")
def streets(authorization: str = Header("")):
    return street_layer(identity(authorization))


def street_layer(role):
    if role not in ("coordinator", "volunteer", "backup"):
        raise HTTPException(403, "Outreach roles only")
    try:
        graph = delhi()
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Road asset unavailable") from exc
    return reply(
        [
            [graph.nodes[a]["point"], graph.nodes[b]["point"]]
            for a, b in graph.edges
            if a < b or not graph.has_edge(b, a)
        ],
        1,
    )


def scoped(s, role, v):
    if role == "coordinator":
        s["roadAsset"] = SOURCE.is_file()
    for r in s["rows"]:
        r["pending"] = priority(r, s["clock"])
    if role == "coordinator" and s.get("roads"):
        s["edges"] = list(delhi().edges)
    if role == "household":
        s = {
            "scenario": s.get("scenario"),
            "roads": s.get("roads", False),
            "rows": s["rows"][:1],
            "clock": s["clock"],
            "categories": categories,
        }
    if role in ("volunteer", "backup"):
        worker = int(role == "backup")
        if worker and "backup" not in s:
            raise HTTPException(403, "Coordinator must enable volunteer 02")
        member = team(s)[worker]
        s["route"] = assigned(s, worker)
        s.update(
            available=member["available"],
            started=member.get("started"),
            transit=member.get("transit"),
            position=member["position"],
            clock=max(s["clock"], member.get("elapsed", 0)),
        )
        for field in ("backup", "completed", "elapsed", "summary", "segment", "window"):
            s.pop(field, None)
        if not s["approved"]:
            s["route"] = []
        s["rows"] = [s["rows"][leg["id"]] for leg in s["route"]]
        for r in s["rows"]:
            for k in ("reasons", "score", "factors"):
                r.pop(k)
    return reply(dict(**s, mode="DRILL", role=role), v)


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    target: int = Field(default=0, ge=0, lt=1000)
    category: str = Field(default="", max_length=64)
    reviewed: bool = False
    segment: list[int] | None = Field(default=None, min_length=2, max_length=2)
    delay: int = Field(default=0, ge=0, le=6900, multiple_of=300)
    duration: int = Field(default=300, ge=300, le=7200, multiple_of=300)
    number: int = Field(default=17, ge=0, le=999999)


def update_window(s):
    if "window" in s:
        start, end = s["window"]
        s["closed"] = start <= s["clock"] < end
        if s["clock"] >= end:
            del s["window"]


def act(s, role, action, a, optimize=None):
    if optimize is None:
        optimize = plan
    worker = int(role == "backup")
    if worker and "backup" not in s:
        raise HTTPException(403, "Volunteer unavailable")
    member = team(s)[worker]
    mine = assigned(s, worker)
    if a.target >= len(s["rows"]):
        raise HTTPException(404, "Unknown drill record")
    r = s["rows"][a.target]
    if role == "household" and not r.get("consent", True):
        raise HTTPException(403, "Responses erased. Wait for a new drill.")
    if s["clock"] >= 7200 and action not in (
        "fulfill",
        "reset",
        "delhi",
        "large",
        "availability",
    ):
        raise HTTPException(409, "Drill deadline passed")
    if role == "household" and a.target == 0 and action in ("ack", "help"):
        if action == "help":
            if a.category not in categories:
                raise HTTPException(422, "Unknown request")
            if a.category not in r["help"]:
                r["help"].append(a.category)
        else:
            r["ack"] = True
    elif role == "coordinator":
        if action == "plan":
            s["route"] = optimize(s)
            s["approved"] = False
            return
        if action == "approve":
            if not a.reviewed or not valid(s):
                raise HTTPException(409, "Review safety and feasibility")
            s["approved"] = True
            return
        if action == "release" and a.reviewed and s.get("paused"):
            for person in team(s):
                if person.get("transit"):
                    if a.category != "origin":
                        raise HTTPException(409, "Confirm return to original endpoint")
                    person["position"] = person.pop("transit")[0]
                person["started"] = None
            # Keep pause set until plan() validates the replacement.
        elif action == "standdown" and a.reviewed and a.target < len(team(s)):
            # Coordinator has independently checked the volunteer stopped.
            # Never release the other worker's frozen leg.
            offline = team(s)[a.target]
            if offline.get("transit"):
                if a.category != "origin":
                    raise HTTPException(409, "Verify return to origin before release")
                offline["position"] = offline.pop("transit")[0]
            offline.update(available=False, started=None)
        elif action == "backup" and "backup" not in s:
            s["backup"] = {
                "position": s.get("home", 0),
                "available": True,
                "elapsed": s["clock"],
            }
        elif action == "schedule":
            if s["closed"] or s.get("window"):
                raise HTTPException(409, "Clear existing restriction first")
            if not s.get("roads") or not a.segment or not delhi().has_edge(*a.segment):
                raise HTTPException(422, "Select a Delhi road edge")
            start = s["clock"] + a.delay
            end = start + a.duration
            if end > 7200:
                raise HTTPException(422, "Window exceeds drill")
            if a.category not in ("", "Ice", "Flooding", "Access restricted"):
                raise HTTPException(422, "Unknown closure reason")
            s["restriction_reason"] = a.category or "Access restricted"
            s.update(segment=a.segment, window=[start, end], closed=start == s["clock"])
        elif action == "closure":
            if s.pop("window", None):
                s["closed"] = False
            else:
                if s.get("roads") and not s["closed"] and s["route"]:
                    path = s["route"][0]["path"]
                    if len(path) > 1:
                        s["segment"] = (
                            s["transit"][:2]
                            if path[0] == -1 and s.get("transit")
                            else path[:2]
                        )
                s["closed"] = not s["closed"]
        elif action == "advance":
            s["clock"] = min(s["clock"] + 300, 7200)
            update_window(s)
            if s.get("scenario"):
                from .scenarios import step as scenario_step

                scenario_step(s)

            if s["clock"] >= 7200:
                s.update(approved=False, route=[], summary=None, paused=True)
                return
        elif action == "reset" and a.reviewed:
            from .scenarios import SCENARIOS, scenario

            if a.category and a.category not in SCENARIOS:
                raise HTTPException(422, "Unknown scenario")
            s.clear()
            s.update(scenario(a.number, a.category) if a.category else seed(a.number))
            return
        elif action in ("delhi", "large") and a.reviewed:
            try:
                new = road_seed(a.number, 1000 if action == "large" else 100)
            except RoadPlacementError as exc:
                raise HTTPException(
                    409,
                    "Cannot place all households on connected roads. Current drill unchanged.",
                ) from exc
            except (OSError, ValueError) as exc:
                raise HTTPException(503, "Verified OSM extract unavailable") from exc
            s.clear()
            s.update(new)
            return
        elif action == "fulfill" and a.reviewed and a.category in r["help"]:
            r["help"].remove(a.category)
            r["fulfilled"].append(a.category)
        else:
            raise HTTPException(422, "Invalid action")
    elif role in ("volunteer", "backup") and action == "availability":
        member["available"] = not member["available"]
    elif (
        role in ("volunteer", "backup")
        and action in ("Reached", "Unreached", "start", "move")
        and s["approved"]
        and mine
        and mine[0]["id"] == a.target
    ):
        if action == "start":
            member["started"] = a.target
            return
        leg = mine[0]
        if action == "move":
            if member.get("started") != a.target or len(leg["path"]) < 2:
                raise HTTPException(409, "Start a moving leg first")
            g, _, _ = snapshot(s, planning=True)
            u, v = leg["path"][:2]
            if not g.has_edge(u, v):
                raise HTTPException(409, "Review blocked leg")
            duration = g[u][v]["seconds"]
            step = duration if member.get("transit") else max(1, duration // 2)
            member["elapsed"] = max(s["clock"], member.get("elapsed", 0)) + step
            if step == duration:
                member.pop("transit", None)
                member["position"] = v
                leg["path"] = leg["path"][1:]
            else:
                member["transit"] = [u, v, step]
                member["position"] = -1 - worker
                leg["path"][0] = member["position"]
            s["approved"] = False
            s["route"] = optimize(s)
            return
        member.pop("transit", None)
        s["route"].remove(leg)
        member.update(
            started=None,
            completed=member.get("completed", 0) + 1,
            elapsed=leg["finish"],
            position=r["node"],
        )
        r["contact"] = action
        s["clock"] = max(s["clock"], min(p.get("elapsed", 0) for p in team(s)))
        if "window" in s:
            update_window(s)
            s["approved"] = False
            s["route"] = optimize(s)
            return
        s["approved"] = bool(s["route"])
        return
    else:
        raise HTTPException(403, "Outside drill scope")
    s["approved"] = False
    if s["route"] or s.get("summary") or s.get("paused"):
        s["route"] = optimize(s)


@app.post(prefix + "/drills/current/{action}")
def change(
    action: str,
    a: Action,
    idempotency_key: Annotated[uuid.UUID, Header()],
    if_match: Annotated[int, Header()],
    authorization: str = Header(""),
):
    role = identity(authorization)
    key = (role, str(idempotency_key))
    payload = json.dumps(
        [
            action,
            if_match,
            a.model_dump(
                exclude=set()
                if action == "schedule"
                else {"segment", "delay", "duration"}
            ),
        ]
    )
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        hashed = hashlib.sha256(payload.encode()).hexdigest()
        old = c.execute(
            "SELECT input,result FROM operations WHERE actor=? AND key=?", key
        ).fetchone()
        if old:
            if old[0] not in (hashed, payload):
                raise HTTPException(409, "Key reused")
            return json.loads(old[1])
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        if v != if_match:
            raise HTTPException(409, "Drill changed. Review refreshed state.")
        s = json.loads(body)
        act(s, role, action, a)
        if action in ("reset", "delhi", "large"):
            c.execute("DELETE FROM subscriptions")
            c.execute("DELETE FROM notices")
            c.execute("UPDATE alert_epoch SET revision=? WHERE id=1", (v + 1,))
            c.execute("UPDATE outbox SET state='EXPIRED' WHERE state='QUEUED'")
        c.execute("DELETE FROM operations WHERE created<datetime('now','-7 days')")
        c.execute("DELETE FROM bindings WHERE expires<unixepoch()")
        c.execute("DELETE FROM outbox WHERE expires<unixepoch()-604800")
        result = reply({"mode": "DRILL", "action": action}, v + 1)
        c.execute(
            "UPDATE drill SET body=?,version=version+1 WHERE id=1", (json.dumps(s),)
        )
        c.execute(
            "INSERT INTO operations(actor,key,input,result) VALUES(?,?,?,?)",
            (*key, hashed, json.dumps(result)),
        )
        return result


@app.post(prefix + "/alerts/import")
def preview(authorization: str = Header("")):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")
    from .alerts import refresh

    data = refresh()
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        return apply_preview(c, data)


def apply_preview(c, data):
    from datetime import UTC, datetime

    from .alerts import activation_records, targets
    from .notices import reconcile

    attempt = data["attempt"]
    changed = c.execute(
        """INSERT INTO cap_snapshot VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET attempt=excluded.attempt,history=excluded.history WHERE excluded.attempt>=cap_snapshot.attempt""",
        (attempt, json.dumps(activation_records(data))),
    ).rowcount
    if changed:
        reconcile(c, data["history"], datetime.now(UTC))
    version, body = c.execute("SELECT version,body FROM drill").fetchone()
    rows = json.loads(body)["rows"]
    for record in data["history"]:
        for info in record["info"]:
            codes = {
                tuple(code)
                for area in info["areas"]
                for code in area.get("geocodes", [])
            }
            verified = [
                {tuple(code) for code in r.get("verified_codes", [])} for r in rows
            ]
            info["unresolved_codes"] = sorted(codes.difference(*verified))
            info["matched"] = sum(
                targets(info, row.get("point"), group)
                for row, group in zip(rows, verified, strict=True)
            )
    return reply(data, version)


@app.get(prefix + "/notifications")
def notifications(authorization: str = Header(""), before: int = 2**63 - 1):
    from .notices import history

    if identity(authorization) != "household":
        raise HTTPException(403, "Household only")
    if not 0 < before < 2**63:
        raise HTTPException(422, "Invalid cursor")
    with closing(connect()) as c, c:
        c.execute("BEGIN")
        version = c.execute("SELECT version FROM drill").fetchone()[0]
        return reply(history(c, 0, before), version)


class NoticeAction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["subscribe", "withdraw", "activate", "cancel"]
    digest: str = Field(default="", pattern="^[a-f0-9]{64}$")
    reviewed: bool


@app.post(prefix + "/notifications")
def notice_action(
    a: NoticeAction, authorization: str = Header(""), if_match: int = Header()
):
    role = identity(authorization)
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        return apply_notice(c, a, role, if_match)


def apply_notice(c, a, role, if_match):
    from datetime import UTC, datetime

    from .notices import publish

    household = a.action in ("subscribe", "withdraw")
    if not a.reviewed or role != ("household" if household else "coordinator"):
        raise HTTPException(403, "Role and review required")
    version, epoch = c.execute(
        "SELECT version,revision FROM drill JOIN alert_epoch USING(id)"
    ).fetchone()
    if version != if_match:
        raise HTTPException(409, "Reload the current exercise")
    if a.action == "subscribe":
        body = c.execute("SELECT body FROM drill").fetchone()[0]
        if not json.loads(body)["rows"][0].get("consent", True):
            raise HTTPException(409, "Responses erased until reset")
        count = c.execute(
            "INSERT OR IGNORE INTO subscriptions VALUES(?,0)", (epoch,)
        ).rowcount
    elif a.action == "withdraw":
        c.execute("DELETE FROM notices WHERE epoch=? AND subject=0", (epoch,))
        count = c.execute(
            "DELETE FROM subscriptions WHERE epoch=? AND subject=0", (epoch,)
        ).rowcount
    elif a.action == "cancel":
        count = c.execute(
            "UPDATE notices SET status='Withdrawn' WHERE epoch=? AND digest=? AND status='Active'",
            (epoch, a.digest),
        ).rowcount
    else:
        row = c.execute("SELECT attempt,history FROM cap_snapshot").fetchone()
        if not row or not 0 <= time.time() - row[0] <= 300:
            raise HTTPException(409, "Refresh source first")
        try:
            count = publish(c, json.loads(row[1]), a.digest, datetime.now(UTC))
        except ValueError as exc:
            raise HTTPException(409, "Revision unavailable") from exc
    result = reply(
        {"mode": "DRILL", "action": "notifications/" + a.action, "changed": count},
        version,
    )
    c.execute(
        "INSERT INTO operations(actor,key,input,result) VALUES(?,?,?,?)",
        (role, str(uuid.uuid4()), a.digest, json.dumps(result)),
    )
    return result


@app.get(prefix + "/audit")
def audit(authorization: str = Header("")):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")
    with closing(connect()) as c:
        rows = c.execute(
            "SELECT actor,created,result FROM operations ORDER BY rowid DESC LIMIT 50"
        ).fetchall()
    return reply(
        [
            {"role": actor, "created": created, **json.loads(result)}
            for actor, created, result in rows
        ],
        1,
    )


@app.get(prefix + "/benchmarks/roads01")
def measurements(authorization: str = Header("")):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")
    path = Path("evidence/roads01.jsonl")
    if not path.is_file():
        raise HTTPException(404, "No measurement file")
    return reply(
        [
            json.loads(line)
            for line in path.read_text(encoding="utf-8-sig").splitlines()
        ],
        1,
    )


def callback_secret(name, local_name):
    from .parameters import Unavailable, parameters

    if os.getenv("CALLBACK_CONFIG", "local") == "local" and not os.getenv(
        "AWS_LAMBDA_FUNCTION_NAME"
    ):
        return os.getenv(local_name)
    if os.getenv("CALLBACK_CONFIG") != "ssm":
        raise HTTPException(503, "Channel disabled")
    try:
        return parameters.get(name)
    except Unavailable:
        raise HTTPException(503, "Channel unavailable") from None


@app.get(prefix + "/webhooks/whatsapp")
def challenge(request: Request):
    from fastapi.responses import PlainTextResponse

    return PlainTextResponse(verify_challenge(request.query_params))


def verify_challenge(q):
    secret = callback_secret("meta-verify", "WHATSAPP_VERIFY_TOKEN")
    if (
        not secret
        or q.get("hub.mode") != "subscribe"
        or not secrets.compare_digest(
            q.get("hub.verify_token", "").encode(), secret.encode()
        )
    ):
        raise HTTPException(403, "Invalid challenge")
    return q.get("hub.challenge", "")


@app.get(prefix + "/delivery")
def delivery(authorization: str = Header("")):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")
    with closing(connect()) as c:
        totals = c.execute(
            "SELECT provider,state,count(*) FROM outbox GROUP BY provider,state"
        ).fetchall()
    return reply(
        [
            {"provider": channel, "state": state, "count": count}
            for channel, state, count in totals
        ],
        1,
    )


@app.post(prefix + "/webhooks/{provider}")
async def webhook(provider: Literal["telegram", "whatsapp"], request: Request):
    from starlette.concurrency import run_in_threadpool

    from .providers import verify

    if provider == "telegram" and os.getenv("TELEGRAM_MODE", "webhook") != "webhook":
        raise HTTPException(503, "Webhook disabled")
    secret = callback_secret(
        "telegram-webhook" if provider == "telegram" else "meta-app",
        "TELEGRAM_WEBHOOK_SECRET" if provider == "telegram" else "WHATSAPP_APP_SECRET",
    )
    if not secret:
        raise HTTPException(503, "Channel unavailable")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 65536:
            raise HTTPException(413, "Payload limit")
        raw.extend(chunk)
    signature = request.headers.get(
        "x-telegram-bot-api-secret-token"
        if provider == "telegram"
        else "x-hub-signature-256"
    )
    try:
        receipt = verify(provider, secret, signature, bytes(raw))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise HTTPException(403, "Invalid reply") from exc

    def commit():
        with closing(connect()) as c, c:
            c.execute("BEGIN IMMEDIATE")
            return apply_callbacks(c, receipt)

    return await run_in_threadpool(commit)


def apply_callbacks(c, receipt, optimize=None):
    from .providers import DeliveryStatus, reconcile, redeem

    events = receipt if isinstance(receipt, list) else [receipt]
    outcomes = []
    for event in events:
        c.execute("SAVEPOINT callback")
        try:
            outcomes.append(
                reconcile(c, event)
                if isinstance(event, DeliveryStatus)
                else redeem(c, event, optimize)
            )
        except (AttributeError, ValueError) as exc:
            c.execute("ROLLBACK TO callback")
            if len(events) == 1:
                raise HTTPException(409, "Invalid or stale binding") from exc
            outcomes.append("rejected")
        c.execute("RELEASE callback")
    return {"outcome": outcomes[0]} if len(events) == 1 else {"outcomes": outcomes}


@app.get(prefix + "/layers/river")
def river(request: Request, authorization: str = Header("")):
    if (
        identity(authorization) != "coordinator"
        or os.getenv("LOCAL_DRILL") != "1"
        or request.client is None
        or request.client.host != "127.0.0.1"
    ):
        raise HTTPException(403, "Private local review only")
    from .hazard import overlay

    try:
        return reply(overlay(), 1)
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Verified local raster unavailable") from exc


# Foreground sharing is deliberately ephemeral, single-process and local only.
fixes: dict[str, dict] = {}
fix_lock = Lock()


class CoarseFix(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    latitude_cell: int = Field(ge=-9000, le=9000)
    longitude_cell: int = Field(ge=-18000, le=18000)
    accuracy: int = Field(ge=0, le=500)
    observed: int
    consent: Literal[True]


def check_share(state, role, revision, expected, fix):
    if role not in ("volunteer", "backup"):
        raise HTTPException(403, "Volunteer only")
    if (
        revision != expected
        or not state["approved"]
        or state.get("pendingPlan")
        or state.get("paused")
        or not assigned(state, int(role == "backup"))
    ):
        raise HTTPException(409, "Assignment changed")
    age = time.time() - fix.observed / 1000
    if not -1 <= age < 30:
        raise HTTPException(422, "Stale observation")
    return age


def clear_fix(role, stamp=None):
    with fix_lock:
        if stamp is None or fixes.get(role, {}).get("observed") == stamp:
            fixes.pop(role, None)


@app.post(prefix + "/position")
def share_position(
    fix: CoarseFix, authorization: str = Header(""), if_match: int = Header()
):
    role = identity(authorization)
    if role not in ("volunteer", "backup"):
        raise HTTPException(403, "Volunteer only")
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        state = json.loads(body)
        age = check_share(state, role, v, if_match, fix)
        with fix_lock:
            if fixes.get(role, {}).get("observed", 0) >= fix.observed:
                raise HTTPException(409, "Old observation")
            fixes[role] = {**fix.model_dump(), "revision": v}
        timer = Timer(30 - age, clear_fix, args=(role, fix.observed))
        timer.daemon = True
        timer.start()
    return reply({"shared": True}, v)


@app.delete(prefix + "/position")
def stop_position(authorization: str = Header("")):
    role = identity(authorization)
    if role not in ("volunteer", "backup"):
        raise HTTPException(403, "Volunteer only")
    clear_fix(role)
    return {"stopped": True}


@app.get(prefix + "/position")
def positions(authorization: str = Header("")):
    coordinator(authorization)
    with closing(connect()) as c:
        v = c.execute("SELECT version FROM drill").fetchone()[0]
    with fix_lock:
        return reply(
            {
                k: f
                for k, f in fixes.items()
                if f["revision"] == v and time.time() * 1000 - f["observed"] < 30000
            },
            v,
        )


@app.get(prefix + "/subject")
def export_subject(authorization: str = Header("")):
    if identity(authorization) != "household":
        raise HTTPException(403, "Household only")
    with closing(connect()) as c, c:
        c.execute("BEGIN")
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        return response_export(c, v, json.loads(body))


def response_export(c, v, state):
    row = state["rows"][0]
    return reply(
        {
            "responses": {k: row[k] for k in ("ack", "help", "fulfilled", "contact")},
            "subscribed": bool(
                c.execute("SELECT 1 FROM subscriptions WHERE subject=0").fetchone()
            ),
            "notifications": c.execute(
                "SELECT reference,detail,status FROM notices WHERE subject=0"
            ).fetchall(),
            "delivery": c.execute("SELECT provider,state FROM outbox").fetchall(),
        },
        v,
    )


@app.delete(prefix + "/subject")
def erase_subject(
    authorization: str = Header(""), if_match: int = Header(), x_confirm: str = Header()
):
    if identity(authorization) != "household" or x_confirm != "erase":
        raise HTTPException(403, "Household confirmation required")
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        state = json.loads(body)
        clear_subject(c, state, v, if_match)
        state["route"] = plan(state) if state["route"] else []
        state["summary"] = None
        c.execute("UPDATE drill SET version=version+1,body=?", (json.dumps(state),))
    return reply({"erased": True}, v + 1)


def clear_subject(c, state, v, if_match):
    row = state["rows"][0]
    if (
        v != if_match
        or row["help"]
        or any(m.get("started") == 0 for m in team(state))
        or c.execute("SELECT 1 FROM outbox WHERE state='SENDING'").fetchone()
    ):
        raise HTTPException(
            409, "Refresh and resolve active requests, visits and sending first"
        )
    # This single-household adapter binds all external replies to subject zero.
    for table in (
        "reply_actions",
        "bindings",
        "pending_status",
        "outbox",
        "subscriptions",
        "notices",
    ):
        c.execute("DELETE FROM " + table)
    c.execute("DELETE FROM operations WHERE actor='household'")
    c.execute("UPDATE alert_epoch SET revision=?", (v + 1,))
    row.update(ack=False, fulfilled=[], contact="Pending", consent=False, factors={})
    for field in ("score", "reasons", "pending"):
        row.pop(field, None)
    state["summary"] = None
    state["route"] = [leg for leg in state["route"] if leg["id"] != 0]
    state["approved"] = False


def coordinator(authorization):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")


def run_job(key, attempt):
    with closing(connect()) as c:
        with c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute(
                "UPDATE planning SET status='running',updated=unixepoch() WHERE id=? AND attempt=? AND status='queued'",
                (key, attempt),
            ).rowcount:
                return
            rev = c.execute(
                "SELECT revision FROM planning WHERE id=?", (key,)
            ).fetchone()[0]
            record = c.execute(
                "SELECT body FROM drill WHERE id=1 AND version=?", (rev,)
            ).fetchone()
            if not record:
                c.execute("UPDATE planning SET status='stale' WHERE id=?", (key,))
                return
        # Solve outside the write transaction. Cancellation fences publication.
        try:
            state = json.loads(record[0])
            act(state, "coordinator", "plan", Action())
            if state["route"] and not valid(state):
                raise ValueError("Invalid proposal")
        except (OSError, ValueError, KeyError, TypeError):
            with c:
                c.execute(
                    "UPDATE planning SET status='failed',updated=unixepoch() WHERE id=? AND attempt=? AND status='running'",
                    (key, attempt),
                )
            return
        with c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute(
                "SELECT 1 FROM planning WHERE id=? AND attempt=? AND status='running'",
                (key, attempt),
            ).fetchone():
                return
            changed = c.execute(
                "UPDATE drill SET body=?,version=version+1 WHERE id=1 AND version=?",
                (json.dumps(state), rev),
            ).rowcount
            c.execute(
                "UPDATE planning SET status=?,updated=unixepoch() WHERE id=?",
                ("proposed" if changed else "stale", key),
            )


@app.post(prefix + "/jobs", status_code=202)
def submit_job(
    background: BackgroundTasks,
    idempotency_key: Annotated[uuid.UUID, Header()],
    if_match: Annotated[int, Header()],
    authorization: str = Header(""),
):
    coordinator(authorization)
    key = str(idempotency_key)
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("DELETE FROM planning WHERE updated<unixepoch()-604800")
        old = c.execute("SELECT revision FROM planning WHERE id=?", (key,)).fetchone()
        if old and old[0] != if_match:
            raise HTTPException(409, "Key reused")
        if not old:
            if not c.execute(
                "SELECT 1 FROM drill WHERE version=?", (if_match,)
            ).fetchone():
                raise HTTPException(409, "Refresh before planning")
            if c.execute(
                "SELECT 1 FROM planning WHERE status IN ('queued','running') AND updated>unixepoch()-120"
            ).fetchone():
                raise HTTPException(409, "Planning already active")
            c.execute(
                "INSERT INTO planning VALUES(?,?,'queued',1,unixepoch())",
                (key, if_match),
            )
            background.add_task(run_job, key, 1)
    return job_status(idempotency_key, authorization)


@app.get(prefix + "/jobs/{job}")
def job_status(job: uuid.UUID, authorization: str = Header("")):
    coordinator(authorization)
    with closing(connect()) as c:
        row = c.execute(
            "SELECT revision,status,attempt FROM planning WHERE id=?", (str(job),)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Unknown job")
        return reply({"id": str(job), "status": row[1], "attempt": row[2]}, row[0])


@app.post(prefix + "/jobs/{job}/{operation}")
def control_job(
    job: uuid.UUID,
    operation: Literal["cancel", "retry"],
    background: BackgroundTasks,
    authorization: str = Header(""),
):
    coordinator(authorization)
    key = str(job)
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        if operation == "cancel":
            c.execute(
                "UPDATE planning SET status='cancelled',updated=unixepoch() WHERE id=? AND status IN ('queued','running')",
                (key,),
            )
        else:
            row = c.execute(
                "UPDATE planning SET status='queued',attempt=attempt+1,updated=unixepoch() WHERE id=? AND attempt<3 AND (status='failed' OR (status IN ('queued','running') AND updated<=unixepoch()-120)) AND revision=(SELECT version FROM drill WHERE id=1) RETURNING attempt",
                (key,),
            ).fetchone()
            if not row:
                raise HTTPException(409, "Job cannot be retried")
            background.add_task(run_job, key, row[0])
    return job_status(job, authorization)


if os.path.isdir("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))

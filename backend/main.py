import json
import os
import secrets
import sqlite3
import uuid
from contextlib import closing
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .drill import plan, priority, road_seed, seed, valid

app = FastAPI()
prefix = "/api/v1"
sessions: dict[str, str] = {}
db = "warning.db"
categories = [
    "Blankets",
    "Warm clothing",
    "Heating assistance",
    "Shelter information",
    "Welfare check",
    "Other",
]


def connect():
    c = sqlite3.connect(db, timeout=15)
    c.executescript("""
 CREATE TABLE IF NOT EXISTS drill(id INTEGER PRIMARY KEY, version INTEGER, body TEXT);
 CREATE TABLE IF NOT EXISTS operations(actor TEXT,key TEXT,input TEXT,result TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(actor,key));
 PRAGMA user_version=1;
 """)
    c.execute("INSERT OR IGNORE INTO drill VALUES(1,1,?)", (json.dumps(seed()),))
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
    role: Literal["household", "coordinator", "volunteer"],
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
    sessions[token] = role
    return reply(token, 1)


def identity(authorization):
    role = (
        sessions.get(authorization.removeprefix("Bearer "))
        if authorization.startswith("Bearer ")
        else None
    )
    if not role:
        raise HTTPException(401, "Re-enter the drill")
    return role


@app.get(prefix + "/inbox")
def inbox(authorization: str = Header("")):
    role = identity(authorization)
    with closing(connect()) as c:
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
    s = json.loads(body)
    for r in s["rows"]:
        r["pending"] = priority(r, s["clock"])
    if role == "household":
        s = {
            "roads": s.get("roads", False),
            "rows": s["rows"][:1],
            "clock": s["clock"],
            "categories": categories,
        }
    if role == "volunteer":
        s.pop("summary", None)
        if not s["approved"]:
            s["route"] = []
        s["rows"] = [s["rows"][leg["id"]] for leg in s["route"]]
        for r in s["rows"]:
            for k in ("reasons", "score", "factors"):
                r.pop(k)
    return reply(dict(**s, mode="DRILL", role=role), v)


class Action(BaseModel):
    target: int = Field(default=0, ge=0, lt=100)
    category: str = ""
    reviewed: bool = False
    number: int = Field(default=17, ge=0, le=999999)


def act(s, role, action, a):
    r = s["rows"][a.target]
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
            s["route"] = plan(s)
            s["approved"] = False
            return
        if action == "approve":
            if not a.reviewed or not valid(s):
                raise HTTPException(409, "Review safety and feasibility")
            s["approved"] = True
            return
        if action == "release" and a.reviewed and s.get("paused"):
            s.update(started=None, paused=False)
        elif action == "closure":
            if s.get("roads") and not s["closed"] and s["route"]:
                path = s["route"][0]["path"]
                if len(path) > 1:
                    s["segment"] = path[:2]
            s["closed"] = not s["closed"]
        elif action == "advance":
            s["clock"] += 300
        elif action == "reset" and a.reviewed:
            s.clear()
            s.update(seed(a.number))
            return
        elif action == "delhi" and a.reviewed:
            try:
                new = road_seed(a.number)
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
    elif role == "volunteer" and action == "availability":
        s["available"] = not s["available"]
    elif (
        role == "volunteer"
        and action in ("Reached", "Unreached", "start")
        and s["approved"]
        and s["route"]
        and s["route"][0]["id"] == a.target
    ):
        if action == "start":
            s["started"] = a.target
            return
        leg = s["route"].pop(0)
        s.update(started=None, completed=s.get("completed", 0) + 1)
        r["contact"] = action
        s.update(clock=leg["finish"], position=r["node"], approved=bool(s["route"]))
        return
    else:
        raise HTTPException(403, "Outside drill scope")
    s["approved"] = False
    if s["route"] or s.get("summary") or s.get("paused"):
        s["route"] = plan(s)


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
    payload = json.dumps([action, if_match, a.model_dump()])
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        old = c.execute(
            "SELECT input,result FROM operations WHERE actor=? AND key=?", key
        ).fetchone()
        if old:
            if old[0] != payload:
                raise HTTPException(409, "Key reused")
            return json.loads(old[1])
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        if v != if_match:
            raise HTTPException(409, "Drill changed. Review refreshed state.")
        s = json.loads(body)
        act(s, role, action, a)
        result = reply({"mode": "DRILL", "action": action}, v + 1)
        c.execute(
            "UPDATE drill SET body=?,version=version+1 WHERE id=1", (json.dumps(s),)
        )
        c.execute(
            "INSERT INTO operations(actor,key,input,result) VALUES(?,?,?,?)",
            (*key, payload, json.dumps(result)),
        )
        return result


@app.post(prefix + "/alerts/import")
def preview(authorization: str = Header("")):
    if identity(authorization) != "coordinator":
        raise HTTPException(403, "Coordinator only")
    from .alerts import refresh

    return reply(refresh(), 1)


if os.path.isdir("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))

"""Loopback static host and serialized SAM Local transport. No SQLite."""

import threading

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
lock = threading.Lock()


def invoke(event):
    with lock:
        response = httpx.post(
            "http://127.0.0.1:3052/2015-03-31/functions/Trial/invocations",
            json=event,
            trust_env=False,
            timeout=95,
        )
        response.raise_for_status()
        return response.json()


@app.api_route("/api/v1/{path:path}", methods=["GET", "POST", "DELETE"])
async def api(path: str, request: Request):
    headers = request.headers
    if headers.get("origin", "http://127.0.0.1:8092") != "http://127.0.0.1:8092":
        return JSONResponse({}, 403)
    if path.startswith("local/") and headers.get("x-drill") == "synthetic":
        role = path.split("/")[-1]
        if role == "backup":
            status, _ = await run_in_threadpool(
                invoke,
                {
                    "rawPath": "/api/v1/inbox",
                    "headers": {"authorization": "Bearer backup"},
                    "requestContext": {"http": {"method": "GET"}},
                },
            )
            if status != 200:
                return JSONResponse({"message": "Access unavailable"}, 403)
        return {"data": role}
    if path == "logout":
        return {}
    event = {
        "rawPath": request.url.path,
        "requestContext": {"http": {"method": request.method}},
        "headers": {
            k: v
            for k, v in headers.items()
            if k in ("authorization", "if-match", "idempotency-key")
        },
        "body": (await request.body()).decode(),
        "queryStringParameters": dict(request.query_params),
    }
    try:
        status, data = await run_in_threadpool(invoke, event)
        return JSONResponse(data, status)
    except (httpx.HTTPError, ValueError, TypeError):
        return JSONResponse({"message": "SAM Local unavailable"}, 503)


app.mount("/", StaticFiles(directory=".local/sam-ui", html=True))

"""Loopback static host and serialized SAM Local transport. No SQLite."""

import logging
import os
import threading
import time
from uuid import uuid4

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

alternate = os.getenv("WL_ALTERNATE") == "1"
port = 8093 if alternate else 8092
origin = f"http://127.0.0.1:{port}"
lambda_port = 3053 if alternate else 3052
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
lock = threading.Lock()


def invoke(event):
    queued = time.perf_counter()
    with lock:
        started = time.perf_counter()
        response = httpx.post(
            f"http://127.0.0.1:{lambda_port}/2015-03-31/functions/Trial/invocations",
            json=event,
            trust_env=False,
            timeout=95,
        )
        response.raise_for_status()
        if os.getenv("WL_TIMINGS") == "1":
            print(
                "SAM ms",
                event["requestContext"]["http"]["method"],
                "queue",
                round((started - queued) * 1000),
                "invoke",
                round((time.perf_counter() - started) * 1000),
                flush=True,
            )
        result = response.json()
        if (
            not isinstance(result, list)
            or len(result) != 2
            or type(result[0]) is not int
            or not 200 <= result[0] < 600
            or not isinstance(result[1], dict)
        ):
            raise ValueError("Invalid local invocation response")
        return result


@app.api_route("/api/v1/{path:path}", methods=["GET", "POST", "DELETE"])
async def api(path: str, request: Request):
    try:
        response = await drill_response(path, request)
    except (httpx.HTTPError, ValueError) as exc:
        # Keep request bodies, bearer values and URLs out of diagnostics.
        trace = uuid4().hex
        logging.getLogger(__name__).warning(
            "SAM failure %s %s", trace, type(exc).__name__
        )
        response = JSONResponse(
            {"message": "SAM Local unavailable", "trace": trace}, 503
        )
    response.headers["Cache-Control"] = "no-store"
    return response


async def drill_response(path: str, request: Request):
    headers = request.headers
    if headers.get("origin", origin) != origin:
        return JSONResponse({}, 403)
    if path.startswith("local/") and headers.get("x-drill") == "synthetic":
        role = path.removeprefix("local/")
        if request.method != "POST" or role not in (
            "backup",
            "coordinator",
            "household",
            "volunteer",
        ):
            return JSONResponse({"message": "Access unavailable"}, 403)
        if role == "backup":
            status, _ = await run_in_threadpool(
                invoke,
                {
                    "rawPath": "/api/v1/inbox",
                    "headers": {"authorization": "Bearer backup"},
                    "requestContext": {"http": {"method": "GET"}},
                },
            )
            if status >= 500:
                return JSONResponse({"message": "SAM Local unavailable"}, 503)
            if status != 200:
                return JSONResponse({"message": "Access unavailable"}, 403)
        return JSONResponse({"data": role})
    if path == "logout":
        return JSONResponse({})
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
    status, data = await run_in_threadpool(invoke, event)
    return JSONResponse(data, status)


app.mount(
    "/",
    StaticFiles(
        directory=".local/sam-ui-alt" if alternate else ".local/sam-ui",
        html=True,
        check_dir=False,
    ),
)

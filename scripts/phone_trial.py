"""Isolated USB rehearsal. Inject one lost success after a committed help request."""

from pathlib import Path
from uuid import uuid4

from fastapi.responses import JSONResponse

from backend import main


class LostResponse:
    def __init__(self, app):
        self.app = app
        self.first = None

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["path"] != "/api/v1/drills/current/help"
            or scope["method"] != "POST"
        ):
            return await self.app(scope, receive, send)
        key = dict(scope["headers"]).get(b"idempotency-key")
        suppressed = False

        async def capture(message):
            nonlocal suppressed
            if (
                message["type"] == "http.response.start"
                and message["status"] == 200
                and key
            ):
                if self.first is None:
                    self.first = key
                    suppressed = True
                    print(
                        "PHONE DRILL: committed help, replacing first success with 503",
                        flush=True,
                    )
                elif key == self.first:
                    print("PHONE DRILL: same key returned committed result", flush=True)
            if not suppressed:
                await send(message)

        await self.app(scope, receive, capture)
        if suppressed:
            await JSONResponse({"message": "Drill retry"}, status_code=503)(
                scope, receive, send
            )


def create():
    folder = Path("evidence/private")
    folder.mkdir(parents=True, exist_ok=True)
    main.db = str(folder / f"phone-{uuid4()}.db")
    return LostResponse(main.app)


app = create()

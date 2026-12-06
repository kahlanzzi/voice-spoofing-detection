"""WebSocket /api/live (docs/api_design.md §4.9, D51, D52): the handshake checks, before accept.

SessionGuard (api/session_guard.py) passes WebSocket scopes through, so the route checks them itself,
in this order: Origin (403 origin_not_allowed), then the session (401 session_expired), with a store
error answered 500 internal_error. A refusal is an HTTP denial response in the §6 shape when the server
offers the "websocket.http.response" extension (uvicorn --ws websockets-sansio, deploy/api.Dockerfile);
otherwise the socket is closed before accept, which the server answers with HTTP 403.

Never logged: the client address, the session ID, its hash or the Cookie header.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket
from starlette.datastructures import Headers
from starlette.responses import JSONResponse

from api.errors import HTTP_ERRORS, INTERNAL, error_body
from api.session_guard import ERRORS, STATE_KEY, STORE_ERRORS, current_session

log = logging.getLogger("api")

router = APIRouter()

DENIAL_EXTENSION = "websocket.http.response"
CLOSE_INTERNAL_ERROR = 1011  # RFC 6455: the server met an unexpected condition
PLACEHOLDER_MESSAGE = "Live analysis is not available yet."

# Refusal code -> (HTTP status, fixed message).
REFUSALS = {
    "origin_not_allowed": ERRORS["origin_not_allowed"],
    "session_expired": (401, HTTP_ERRORS[401][1]),
    INTERNAL[0]: (500, INTERNAL[1]),
}


async def refuse(websocket: WebSocket, code: str) -> None:
    """Refuse the handshake: a §6 denial response if the server supports one, else close before accept."""
    status, message = REFUSALS[code]
    log.info("live handshake refused, code=%s", code)
    if DENIAL_EXTENSION in websocket.scope.get("extensions", {}):
        await websocket.send_denial_response(JSONResponse(error_body(code, message), status_code=status))
    else:
        await websocket.close()


@router.websocket("/live")
async def live(websocket: WebSocket) -> None:
    app = websocket.app
    config = app.state.config
    headers = Headers(scope=websocket.scope)
    if headers.get("origin") not in frozenset(config.allowed_origins):
        await refuse(websocket, "origin_not_allowed")
        return
    try:
        session = await current_session(app.state.accounts, headers, config.session_idle_minutes)
    except STORE_ERRORS as exc:
        log.error("live session check failed, error=%s", type(exc).__name__)
        await refuse(websocket, INTERNAL[0])
        return
    if session is None:
        await refuse(websocket, "session_expired")
        return
    websocket.scope.setdefault("state", {})[STATE_KEY] = session
    await websocket.accept()
    # L1 placeholder, replaced by the protocol commit.
    await websocket.send_json({"type": "error",
                               "error": {"code": INTERNAL[0], "message": PLACEHOLDER_MESSAGE, "request_id": None},
                               "session_id": None})
    await websocket.close(code=CLOSE_INTERNAL_ERROR)

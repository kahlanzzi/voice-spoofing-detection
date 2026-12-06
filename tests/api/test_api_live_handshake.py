"""WebSocket /api/live handshake (api/routers/live.py): Origin, then session, checked before accept.

The TestClient offers the websocket.http.response extension, so every refusal is a §6 denial response.
The URL is wss:// so the Secure vsd_session cookie is sent (§4.8 Cookie).
"""
import pytest
from starlette.testclient import WebSocketDenialResponse
from starlette.websockets import WebSocketDisconnect

from api.db import StoreError
from api.repository import AccountRepository
from api.live_protocol import LIVE_ERRORS
from api.session_guard import COOKIE
from tests.api.conftest import ANALYST

LIVE = "wss://testserver/api/live"
ORIGIN_REFUSED = {"code": "origin_not_allowed", "message": "The request origin is not allowed.", "request_id": None}
EXPIRED = {"code": "session_expired", "message": "No valid session.", "request_id": None}
INTERNAL = {"code": "internal_error", "message": "An unexpected error occurred.", "request_id": None}
FOREIGN = "https://evil.example"


def denied(test_client, headers=None) -> WebSocketDenialResponse:
    with pytest.raises(WebSocketDenialResponse) as info:
        with test_client.websocket_connect(LIVE, headers=dict(headers or {})):
            pass  # pragma: no cover - the handshake is refused
    return info.value


@pytest.fixture
def origin(config):
    return {"Origin": config.allowed_origins[0]}


def test_no_origin_is_403(client):
    del client.headers["Origin"]
    response = denied(client)
    assert response.status_code == 403
    assert response.json() == {"error": ORIGIN_REFUSED}


def test_a_foreign_origin_is_403_even_with_a_valid_session(client):
    assert client.cookies.get(COOKIE)
    response = denied(client, headers={"Origin": FOREIGN})
    assert response.status_code == 403
    assert response.json() == {"error": ORIGIN_REFUSED}


def test_an_allowed_origin_without_a_cookie_is_401(anon, origin):
    response = denied(anon, headers=origin)
    assert response.status_code == 401
    assert response.json() == {"error": EXPIRED}


def test_an_unknown_cookie_is_401(anon, origin):
    anon.cookies.set(COOKIE, "x" * 43, domain="testserver", path="/api")
    response = denied(anon, headers=origin)
    assert response.status_code == 401
    assert response.json() == {"error": EXPIRED}


def test_a_disabled_accounts_session_is_401(client):
    assert client.app.state.accounts.set_disabled(ANALYST, True) == 1
    response = denied(client)
    assert response.status_code == 401
    assert response.json() == {"error": EXPIRED}


def test_a_store_error_in_the_session_check_is_500(client, monkeypatch):
    def broken(*args, **kwargs):
        raise StoreError("OperationalError")
    monkeypatch.setattr(AccountRepository, "touch_session", broken)
    response = denied(client)
    assert response.status_code == 500
    assert response.json() == {"error": INTERNAL}


def test_an_allowed_origin_and_a_valid_session_is_accepted_and_waits_for_start(client, config):
    # Accepted: the server now waits for start. Under the MockAnalyzer (this client), start is refused (L1-R2).
    with client.websocket_connect(LIVE) as websocket:
        websocket.send_json({"type": "start", "sample_rate": 16000, "format": "pcm_s16le"})
        message = websocket.receive_json()
        with pytest.raises(WebSocketDisconnect) as info:
            websocket.receive_json()
    assert message == {"type": "error",
                       "error": {"code": "analysis_unavailable", "message": LIVE_ERRORS["analysis_unavailable"][1],
                                 "request_id": None},
                       "session_id": None, "retry_after_s": config.analysis_retry_after_s}
    assert info.value.code == 1013

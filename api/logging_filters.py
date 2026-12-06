"""Logging filters for the API container (configs/api_logging.yaml).

uvicorn's websockets-sansio protocol logs every WebSocket handshake on uvicorn.error at INFO as
'%s - "WebSocket %s" ...' with the client address as the first argument. docs/api_design.md section 4.9
logs no client address, so those records are dropped. The match is on the format string (record.msg),
never on the formatted text; every other uvicorn.error record is kept.
"""
from __future__ import annotations

import logging

UVICORN_ERROR = "uvicorn.error"
WEBSOCKET_HANDSHAKE_FORMAT = '%s - "WebSocket %s"'


class DropWebSocketClientAddress(logging.Filter):
    """Drop uvicorn.error records whose format string starts with WEBSOCKET_HANDSHAKE_FORMAT."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not (record.name == UVICORN_ERROR and isinstance(record.msg, str)
                    and record.msg.startswith(WEBSOCKET_HANDSHAKE_FORMAT))

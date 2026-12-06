"""configs/api_logging.yaml (Stage 17 Step 8a): the api logger writes INFO, uvicorn writes no access line,
and uvicorn.error drops its WebSocket handshake lines, which carry the client address (L1, §4.9).

Applied with logging.config.dictConfig as uvicorn --log-config does, then the touched loggers are restored
so other tests' caplog checks are not affected.
"""
from __future__ import annotations

import logging
import logging.config
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
CONFIG = yaml.safe_load((REPO / "configs" / "api_logging.yaml").read_text(encoding="utf-8"))
NAMES = ("api", "uvicorn.error", "uvicorn.access")


@pytest.fixture
def applied():
    saved = {n: (logging.getLogger(n).level, list(logging.getLogger(n).handlers), logging.getLogger(n).propagate,
                 list(logging.getLogger(n).filters))
             for n in NAMES}
    logging.config.dictConfig(CONFIG)
    yield
    for name, (level, handlers, propagate, filters) in saved.items():
        logger = logging.getLogger(name)
        logger.setLevel(level)
        logger.handlers[:] = handlers
        logger.propagate = propagate
        logger.filters[:] = filters


def test_api_logger_writes_info(applied):
    logger = logging.getLogger("api")
    assert logger.isEnabledFor(logging.INFO)
    assert logger.handlers


def test_access_logger_writes_nothing(applied):
    logger = logging.getLogger("uvicorn.access")
    own = [h for h in logger.handlers if not type(h).__module__.startswith("_pytest")]  # pytest adds its capture
    assert not own and not logger.propagate
    assert not logger.isEnabledFor(logging.ERROR)


def test_existing_loggers_are_kept():
    assert CONFIG["disable_existing_loggers"] is False


class _Collect(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record):
        self.records.append(record)


@pytest.fixture
def uvicorn_error(applied):
    """uvicorn.error as the real file configures it, with a handler that keeps what passes its filters."""
    logger = logging.getLogger("uvicorn.error")
    collect = _Collect()
    logger.addHandler(collect)
    yield logger, collect.records
    logger.removeHandler(collect)


def test_uvicorn_error_stays_at_info(applied):
    assert logging.getLogger("uvicorn.error").isEnabledFor(logging.INFO)


@pytest.mark.parametrize("fmt, args", [('%s - "WebSocket %s" [accepted]', ("203.0.113.7:50312", "/api/live")),
                                       ('%s - "WebSocket %s" 403', ("203.0.113.7:50312", "/api/live")),
                                       ('%s - "WebSocket %s" %d', ("203.0.113.7:50312", "/api/live", 401))])
def test_websocket_handshake_lines_with_the_client_address_are_dropped(uvicorn_error, fmt, args):
    logger, records = uvicorn_error
    logger.info(fmt, *args)
    assert records == []


def test_startup_and_the_denial_error_line_are_kept(uvicorn_error):
    logger, records = uvicorn_error
    logger.info("Application startup complete.")
    logger.error("ASGI callable returned without completing handshake.")
    assert [(r.levelname, r.getMessage()) for r in records] == [
        ("INFO", "Application startup complete."),
        ("ERROR", "ASGI callable returned without completing handshake.")]


def test_the_match_is_on_the_format_string_not_the_text(uvicorn_error):
    logger, records = uvicorn_error
    logger.info("%s", '203.0.113.7:50312 - "WebSocket /api/live" 401')  # same text, other format: kept
    assert len(records) == 1

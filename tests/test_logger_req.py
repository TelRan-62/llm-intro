import logging

import httpx
import pytest

from loggers.logger_req import logger


def test_logger_name_is_app():
    assert logger.name == "app"


def test_logger_effective_level_is_debug():
    assert logger.getEffectiveLevel() == logging.DEBUG


async def test_httpx_request_logs_do_not_leak_secrets_to_stdout(caplog):
    """httpx logs 'HTTP Request: GET <full-url>' at INFO level via its own
    'httpx' logger. Since the root logger is configured at DEBUG (see
    loggers/logger_req.py) and 'httpx' had no explicit level, that record
    used to propagate to the root handler and print any secret query params
    (e.g. appid=SECRET123) straight to stdout/log output.

    caplog.at_level(DEBUG) mirrors the app's root-at-DEBUG configuration
    without touching the explicit level we set on the 'httpx' logger, so
    this test distinguishes "suppressed at source" from "just not captured
    by this particular test"."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)
    with caplog.at_level(logging.DEBUG):
        async with httpx.AsyncClient(transport=transport) as client:
            await client.get(
                "https://example.com/weather", params={"appid": "SECRET123"}
            )

        assert "SECRET123" not in caplog.text

        # our own app logger must remain unaffected (still DEBUG, still logs)
        logger.debug("app logger still works after httpx suppression")
        assert "app logger still works after httpx suppression" in caplog.text

import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from middlewares.logging_middleware import logging_middleware


def _make_app():
    app = FastAPI()
    app.middleware("http")(logging_middleware)

    @app.get("/ping")
    async def ping():
        return {"ok": True}

    return app


def test_logs_request_and_response(caplog):
    app = _make_app()
    client = TestClient(app)

    with caplog.at_level(logging.INFO, logger="app"):
        response = client.get("/ping")

    assert response.status_code == 200
    messages = [record.message for record in caplog.records]
    assert any("Request: GET" in m and "/ping" in m for m in messages)
    assert any("Response: 200" in m for m in messages)

import httpx
import pytest
from fastapi import HTTPException

from services.currency import get_exchange_rate


class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json_data = json_data
        self.status_code = status_code

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("error", request=None, response=self)


class _FakeAsyncClient:
    def __init__(self, response=None, exc=None, captured_calls=None):
        self._response = response
        self._exc = exc
        self._captured_calls = captured_calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, params=None, headers=None):
        if self._captured_calls is not None:
            self._captured_calls.append({"url": url, "params": params, "headers": headers})
        if self._exc is not None:
            raise self._exc
        return self._response


def _install_fake_client(monkeypatch, response=None, exc=None, captured_calls=None):
    monkeypatch.setattr(
        "services.currency.httpx.AsyncClient",
        lambda *args, **kwargs: _FakeAsyncClient(
            response=response, exc=exc, captured_calls=captured_calls
        ),
    )


async def test_get_exchange_rate_happy_path(monkeypatch):
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse({"success": True, "info": {"rate": 0.33845}}),
    )

    rate = await get_exchange_rate("ILS", "USD")

    assert rate == 0.33845


async def test_get_exchange_rate_fixer_failure(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({"success": False}))

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "UAH")

    assert exc_info.value.status_code == 400


async def test_get_exchange_rate_unexpected_shape(monkeypatch):
    _install_fake_client(
        monkeypatch, response=_FakeResponse({"success": True, "info": {}})
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "ZZZ")

    assert exc_info.value.status_code == 502


async def test_get_exchange_rate_network_error(monkeypatch):
    _install_fake_client(monkeypatch, exc=httpx.RequestError("boom"))

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "UAH")

    assert exc_info.value.status_code == 502


async def test_get_exchange_rate_upstream_http_error(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({}, status_code=500))

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "UAH")

    assert exc_info.value.status_code == 502


async def test_get_exchange_rate_sends_key_in_header_not_url(monkeypatch):
    captured_calls = []
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse({"success": True, "info": {"rate": 1.0}}),
        captured_calls=captured_calls,
    )
    monkeypatch.setattr("services.currency.API_KEY", "secret-token")

    await get_exchange_rate("USD", "UAH")

    assert len(captured_calls) == 1
    call = captured_calls[0]
    assert call["headers"] == {"apikey": "secret-token"}
    assert "secret-token" not in call["url"]
    assert "secret-token" not in str(call["params"])

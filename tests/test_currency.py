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
    def __init__(self, response=None, exc=None):
        self._response = response
        self._exc = exc

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, params=None):
        if self._exc is not None:
            raise self._exc
        return self._response


def _install_fake_client(monkeypatch, response=None, exc=None):
    monkeypatch.setattr(
        "services.currency.httpx.AsyncClient",
        lambda *args, **kwargs: _FakeAsyncClient(response=response, exc=exc),
    )


async def test_get_exchange_rate_happy_path(monkeypatch):
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse(
            {"success": True, "rates": {"USD": 1.1, "UAH": 44.0}}
        ),
    )

    rate = await get_exchange_rate("USD", "UAH")

    assert rate == 40.0


async def test_get_exchange_rate_fixer_failure(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({"success": False}))

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "UAH")

    assert exc_info.value.status_code == 400


async def test_get_exchange_rate_unknown_code(monkeypatch):
    _install_fake_client(
        monkeypatch, response=_FakeResponse({"success": True, "rates": {"USD": 1.1}})
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_exchange_rate("USD", "ZZZ")

    assert exc_info.value.status_code == 400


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

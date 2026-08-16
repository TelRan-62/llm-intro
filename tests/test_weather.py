import httpx
import pytest
from fastapi import HTTPException

from services.weather import get_weather_summary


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
        "services.weather.httpx.AsyncClient",
        lambda *args, **kwargs: _FakeAsyncClient(response=response, exc=exc),
    )


async def test_get_weather_summary_happy_path(monkeypatch):
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse(
            {
                "main": {"temp": 18.5, "humidity": 60},
                "weather": [{"description": "clear sky"}],
                "wind": {"speed": 3.1},
            }
        ),
    )

    summary = await get_weather_summary("Berlin")

    assert "Berlin" in summary
    assert "18.5" in summary
    assert "clear sky" in summary
    assert "60" in summary
    assert "3.1" in summary


async def test_get_weather_summary_city_not_found(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({}, status_code=404))

    with pytest.raises(HTTPException) as exc_info:
        await get_weather_summary("Atlantis")

    assert exc_info.value.status_code == 400


async def test_get_weather_summary_network_error(monkeypatch):
    _install_fake_client(monkeypatch, exc=httpx.RequestError("boom"))

    with pytest.raises(HTTPException) as exc_info:
        await get_weather_summary("Berlin")

    assert exc_info.value.status_code == 502


async def test_get_weather_summary_upstream_http_error(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({}, status_code=500))

    with pytest.raises(HTTPException) as exc_info:
        await get_weather_summary("Berlin")

    assert exc_info.value.status_code == 502

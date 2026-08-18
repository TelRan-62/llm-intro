import httpx
import pytest
from fastapi import HTTPException

from services.countries import CountryInfo, get_country_info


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
        "services.countries.httpx.AsyncClient",
        lambda *args, **kwargs: _FakeAsyncClient(
            response=response, exc=exc, captured_calls=captured_calls
        ),
    )


def _objects_response(capital="Berlin", currency_code="EUR", currency_name="Euro"):
    return _FakeResponse(
        {
            "data": {
                "objects": [
                    {
                        "capitals": [{"name": capital}],
                        "currencies": [{"code": currency_code, "name": currency_name}],
                    }
                ]
            }
        }
    )


async def test_get_country_info_happy_path(monkeypatch):
    _install_fake_client(monkeypatch, response=_objects_response())

    result = await get_country_info("Germany")

    assert result == CountryInfo(
        capital="Berlin", currency_code="EUR", currency_name="Euro"
    )


async def test_get_country_info_not_found(monkeypatch):
    _install_fake_client(
        monkeypatch, response=_FakeResponse({"data": {"objects": []}})
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_country_info("Atlantis")

    assert exc_info.value.status_code == 400


async def test_get_country_info_picks_exact_code_match_over_first_hit(monkeypatch):
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse(
            {
                "data": {
                    "objects": [
                        {
                            "names": {"common": "American Samoa"},
                            "codes": {"alpha_2": "AS", "alpha_3": "ASM"},
                            "capitals": [{"name": "Pago Pago"}],
                            "currencies": [{"code": "USD", "name": "United States dollar"}],
                        },
                        {
                            "names": {"common": "United States"},
                            "codes": {"alpha_2": "US", "alpha_3": "USA"},
                            "capitals": [{"name": "Washington, D.C."}],
                            "currencies": [{"code": "USD", "name": "United States dollar"}],
                        },
                    ]
                }
            }
        ),
    )

    result = await get_country_info("USA")

    assert result == CountryInfo(
        capital="Washington, D.C.", currency_code="USD", currency_name="United States dollar"
    )


async def test_get_country_info_network_error(monkeypatch):
    _install_fake_client(monkeypatch, exc=httpx.RequestError("boom"))

    with pytest.raises(HTTPException) as exc_info:
        await get_country_info("Germany")

    assert exc_info.value.status_code == 502


async def test_get_country_info_unexpected_shape(monkeypatch):
    _install_fake_client(
        monkeypatch,
        response=_FakeResponse({"data": {"objects": [{"capitals": []}]}}),
    )

    with pytest.raises(HTTPException) as exc_info:
        await get_country_info("Germany")

    assert exc_info.value.status_code == 502


async def test_get_country_info_upstream_http_error(monkeypatch):
    _install_fake_client(monkeypatch, response=_FakeResponse({}, status_code=500))

    with pytest.raises(HTTPException) as exc_info:
        await get_country_info("Germany")

    assert exc_info.value.status_code == 502


async def test_get_country_info_sends_bearer_token_not_in_url(monkeypatch):
    captured_calls = []
    _install_fake_client(
        monkeypatch, response=_objects_response(), captured_calls=captured_calls
    )
    monkeypatch.setattr("services.countries.API_KEY", "secret-token")

    await get_country_info("Germany")

    assert len(captured_calls) == 1
    call = captured_calls[0]
    assert call["headers"] == {"Authorization": "Bearer secret-token"}
    assert "secret-token" not in call["url"]
    assert "secret-token" not in str(call["params"])


async def test_get_country_info_never_interpolates_name_into_url(monkeypatch):
    captured_calls = []
    _install_fake_client(
        monkeypatch, response=_objects_response(), captured_calls=captured_calls
    )

    malicious_name = "../../v5?q=1"
    await get_country_info(malicious_name)

    assert len(captured_calls) == 1
    call = captured_calls[0]
    # the country name must travel only as a query param value, never
    # concatenated into the URL string itself
    assert malicious_name not in call["url"]
    assert call["params"]["q"] == malicious_name

from fastapi.testclient import TestClient

import cache
import routers.travel_routes as travel_routes
from services.countries import CountryInfo

_COUNTRIES = {
    "Ukraine": CountryInfo(capital="Kyiv", currency_code="UAH", currency_name="Hryvnia"),
    "Germany": CountryInfo(capital="Berlin", currency_code="EUR", currency_name="Euro"),
}


async def _fake_get_country_info(name):
    return _COUNTRIES[name]


async def _fake_get_weather_summary(city):
    return f"Weather in {city}: temperature is 20°C"


async def _fake_get_exchange_rate(code_from, code_to):
    return 1.5


def setup_function():
    cache.clear_last_pair()


def teardown_function():
    cache.clear_last_pair()


def _client(monkeypatch):
    monkeypatch.setattr(travel_routes, "get_country_info", _fake_get_country_info)
    monkeypatch.setattr(travel_routes, "get_weather_summary", _fake_get_weather_summary)
    monkeypatch.setattr(travel_routes, "get_exchange_rate", _fake_get_exchange_rate)
    import main

    return TestClient(main.app)


def test_post_strips_disabled_fields_via_middleware(monkeypatch):
    client = _client(monkeypatch)

    response = client.post(
        "/travel/info",
        json={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "iscapital": True,
            "isweather": False,
            "iscurrency": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["capital_to"] == "Berlin"
    assert "weather" not in body
    assert "exchange_rate" not in body
    assert "currency_code_from" not in body


def test_get_uses_cache_after_post(monkeypatch):
    client = _client(monkeypatch)

    client.post(
        "/travel/info",
        json={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "iscapital": False,
            "isweather": False,
            "iscurrency": False,
        },
    )

    response = client.get("/travel/info")

    assert response.status_code == 200
    body = response.json()
    assert body["capital_to"] == "Berlin"
    assert body["currency_code_from"] == "UAH"


def test_get_without_cache_returns_404(monkeypatch):
    client = _client(monkeypatch)

    response = client.get("/travel/info")

    assert response.status_code == 404


def test_invalid_body_returns_400(monkeypatch):
    client = _client(monkeypatch)

    response = client.post("/travel/info", json={"country_from": "Ukraine"})

    assert response.status_code == 400
    assert "detail" in response.json()

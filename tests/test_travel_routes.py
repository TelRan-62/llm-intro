import pytest
from fastapi import FastAPI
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


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear_last_pair()
    yield
    cache.clear_last_pair()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(travel_routes, "get_country_info", _fake_get_country_info)
    monkeypatch.setattr(travel_routes, "get_weather_summary", _fake_get_weather_summary)
    monkeypatch.setattr(travel_routes, "get_exchange_rate", _fake_get_exchange_rate)
    app = FastAPI()
    app.include_router(travel_routes.router)
    return TestClient(app)


def test_post_all_flags_false(client):
    response = client.post(
        "/travel/info",
        json={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "iscapital": False,
            "isweather": False,
            "iscurrency": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["country_from"] == "Ukraine"
    assert body["country_to"] == "Germany"
    assert body["capital_to"] is None
    assert body["weather"] is None
    assert body["exchange_rate"] is None


def test_post_all_flags_true(client):
    response = client.post(
        "/travel/info",
        json={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "iscapital": True,
            "isweather": True,
            "iscurrency": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["capital_to"] == "Berlin"
    assert body["currency_code_from"] == "UAH"
    assert body["currency_code_to"] == "EUR"
    assert body["currency_name_from"] == "Hryvnia"
    assert body["currency_name_to"] == "Euro"
    assert body["exchange_rate"] == 1.5
    assert "Berlin" in body["weather"]


def test_post_weather_only_still_resolves_capital_internally(client):
    response = client.post(
        "/travel/info",
        json={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "iscapital": False,
            "isweather": True,
            "iscurrency": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["capital_to"] is None
    assert "Berlin" in body["weather"]


def test_post_updates_cache(client):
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

    assert cache.get_last_pair() == ("Ukraine", "Germany")


def test_post_invalid_body_returns_422(client):
    response = client.post("/travel/info", json={"country_from": "Ukraine"})

    assert response.status_code == 422


def test_get_with_query_params(client):
    response = client.get(
        "/travel/info", params={"country_from": "Ukraine", "country_to": "Germany"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["capital_to"] == "Berlin"
    assert body["exchange_rate"] == 1.5


def test_get_falls_back_to_cache(client):
    cache.set_last_pair("Ukraine", "Germany")

    response = client.get("/travel/info")

    assert response.status_code == 200
    body = response.json()
    assert body["country_from"] == "Ukraine"
    assert body["country_to"] == "Germany"
    assert body["capital_to"] == "Berlin"


def test_get_without_params_and_empty_cache_returns_404(client):
    response = client.get("/travel/info")

    assert response.status_code == 404


def test_get_with_only_one_param_returns_400(client):
    response = client.get("/travel/info", params={"country_from": "Ukraine"})

    assert response.status_code == 400

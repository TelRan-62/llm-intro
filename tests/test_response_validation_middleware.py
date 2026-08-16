from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from middlewares.response_validation import travel_response_validation_middleware


def _make_app(response_data, flags, path="/travel/info"):
    app = FastAPI()
    app.middleware("http")(travel_response_validation_middleware)

    @app.post(path)
    async def handler(request: Request):
        request.state.travel_flags = flags
        return JSONResponse(response_data)

    return app


def test_strips_field_when_flag_false():
    app = _make_app(
        response_data={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "capital_to": "Berlin",
        },
        flags={"iscapital": False, "isweather": False, "iscurrency": False},
    )
    client = TestClient(app)

    response = client.post("/travel/info")

    assert response.status_code == 200
    assert "capital_to" not in response.json()


def test_keeps_field_when_flag_true():
    app = _make_app(
        response_data={
            "country_from": "Ukraine",
            "country_to": "Germany",
            "capital_to": "Berlin",
        },
        flags={"iscapital": True, "isweather": False, "iscurrency": False},
    )
    client = TestClient(app)

    response = client.post("/travel/info")

    assert response.status_code == 200
    assert response.json()["capital_to"] == "Berlin"


def test_500_when_required_field_missing():
    app = _make_app(
        response_data={"country_from": "Ukraine", "country_to": "Germany"},
        flags={"iscapital": True, "isweather": False, "iscurrency": False},
    )
    client = TestClient(app)

    response = client.post("/travel/info")

    assert response.status_code == 500
    assert "capital_to" in response.json()["detail"]


def test_ignores_paths_other_than_travel_info():
    app = _make_app(
        response_data={"foo": "bar"},
        flags={"iscapital": True, "isweather": True, "iscurrency": True},
        path="/other/path",
    )
    client = TestClient(app)

    response = client.post("/other/path")

    assert response.status_code == 200
    assert response.json() == {"foo": "bar"}

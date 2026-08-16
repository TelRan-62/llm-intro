from fastapi import APIRouter, HTTPException, Request

from cache import get_last_pair, set_last_pair
from models.travel_model import TravelInfoRequest, TravelInfoResponse
from services.countries import get_country_info
from services.currency import get_exchange_rate
from services.weather import get_weather_summary

router = APIRouter(prefix="/travel")

ALL_TRUE_FLAGS = {"iscapital": True, "isweather": True, "iscurrency": True}


async def _build_travel_info(
    country_from: str,
    country_to: str,
    iscapital: bool,
    isweather: bool,
    iscurrency: bool,
) -> TravelInfoResponse:
    country_to_info = None
    if iscapital or isweather or iscurrency:
        country_to_info = await get_country_info(country_to)

    country_from_info = None
    if iscurrency:
        country_from_info = await get_country_info(country_from)

    weather = None
    if isweather:
        weather = await get_weather_summary(country_to_info.capital)

    exchange_rate = None
    if iscurrency:
        exchange_rate = await get_exchange_rate(
            country_from_info.currency_code, country_to_info.currency_code
        )

    return TravelInfoResponse(
        country_from=country_from,
        country_to=country_to,
        capital_to=country_to_info.capital if iscapital else None,
        weather=weather,
        currency_code_from=country_from_info.currency_code if iscurrency else None,
        currency_code_to=country_to_info.currency_code if iscurrency else None,
        currency_name_from=country_from_info.currency_name if iscurrency else None,
        currency_name_to=country_to_info.currency_name if iscurrency else None,
        exchange_rate=exchange_rate,
    )


@router.post("/info", response_model=TravelInfoResponse)
async def post_travel_info(
    payload: TravelInfoRequest, request: Request
) -> TravelInfoResponse:
    request.state.travel_flags = {
        "iscapital": payload.iscapital,
        "isweather": payload.isweather,
        "iscurrency": payload.iscurrency,
    }
    result = await _build_travel_info(
        payload.country_from,
        payload.country_to,
        payload.iscapital,
        payload.isweather,
        payload.iscurrency,
    )
    set_last_pair(payload.country_from, payload.country_to)
    return result


@router.get("/info", response_model=TravelInfoResponse)
async def get_travel_info(
    request: Request,
    country_from: str | None = None,
    country_to: str | None = None,
) -> TravelInfoResponse:
    request.state.travel_flags = ALL_TRUE_FLAGS

    if (country_from is None) != (country_to is None):
        raise HTTPException(
            status_code=400,
            detail="Both country_from and country_to must be provided together",
        )

    if country_from is None and country_to is None:
        cached = get_last_pair()
        if cached is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No country_from/country_to provided and no previous "
                    "successful request found"
                ),
            )
        country_from, country_to = cached

    return await _build_travel_info(country_from, country_to, True, True, True)

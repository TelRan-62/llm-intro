import os
from dataclasses import dataclass

import httpx
from fastapi import HTTPException

from loggers.logger_req import logger

COUNTRIES_URL = "https://api.restcountries.com/countries/v5"
API_KEY = os.environ.get("COUNTRY_API_KEY")

if not API_KEY:
    raise RuntimeError("COUNTRY_API_KEY is not set")


@dataclass
class CountryInfo:
    capital: str
    currency_code: str
    currency_name: str


def _best_match(objects: list[dict], country_name: str) -> dict:
    query = country_name.strip().casefold()
    for item in objects:
        codes = item.get("codes", {})
        if query in (
            str(codes.get("alpha_2", "")).casefold(),
            str(codes.get("alpha_3", "")).casefold(),
        ):
            return item
    for item in objects:
        if item.get("names", {}).get("common", "").casefold() == query:
            return item
    return objects[0]


async def get_country_info(country_name: str) -> CountryInfo:
    logger.debug(f"Fetching country info for '{country_name}'")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                COUNTRIES_URL,
                params={"q": country_name, "limit": 10},
                headers={"Authorization": f"Bearer {API_KEY}"},
            )
    except httpx.RequestError as exc:
        logger.error(f"Countries service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Countries service is unreachable"
        ) from exc

    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.error(f"Countries service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Countries service is unreachable"
        ) from exc

    payload = resp.json()
    objects = payload.get("data", {}).get("objects", [])
    if not objects:
        logger.warning(f"Country '{country_name}' not found")
        raise HTTPException(
            status_code=400, detail=f"Country '{country_name}' not found"
        )

    item = _best_match(objects, country_name)
    try:
        capital = item["capitals"][0]["name"]
        currency = item["currencies"][0]
        currency_code = currency["code"]
        currency_name = currency["name"]
    except (KeyError, IndexError) as exc:
        logger.error(f"Unexpected countries response for '{country_name}': {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Country data incomplete for '{country_name}'",
        ) from exc

    return CountryInfo(
        capital=capital, currency_code=currency_code, currency_name=currency_name
    )

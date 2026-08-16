from dataclasses import dataclass
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from loggers.logger_req import logger

REST_COUNTRIES_URL = "https://restcountries.com/v3.1/name/{name}"


@dataclass
class CountryInfo:
    capital: str
    currency_code: str
    currency_name: str


async def get_country_info(country_name: str) -> CountryInfo:
    logger.debug(f"Fetching country info for '{country_name}'")
    url = REST_COUNTRIES_URL.format(name=quote(country_name, safe=""))
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                url, params={"fullText": "true", "fields": "capital,currencies"}
            )
    except httpx.RequestError as exc:
        logger.error(f"Countries service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Countries service is unreachable"
        ) from exc

    if resp.status_code == 404:
        logger.warning(f"Country '{country_name}' not found")
        raise HTTPException(
            status_code=400, detail=f"Country '{country_name}' not found"
        )
    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.error(f"Countries service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Countries service is unreachable"
        ) from exc

    data = resp.json()
    try:
        item = data[0]
        capital = item["capital"][0]
        currency_code, currency_info = next(iter(item["currencies"].items()))
        currency_name = currency_info["name"]
    except (KeyError, IndexError, StopIteration) as exc:
        logger.error(f"Unexpected countries response for '{country_name}': {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Country data incomplete for '{country_name}'",
        ) from exc

    return CountryInfo(
        capital=capital, currency_code=currency_code, currency_name=currency_name
    )

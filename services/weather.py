import os

import httpx
from fastapi import HTTPException

from loggers.logger_req import logger

WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
API_KEY = os.environ.get('WEATHER_API_KEY')

if not API_KEY:
    raise RuntimeError("WEATHER_API_KEY is not set")


async def get_weather_summary(city: str) -> str:
    logger.debug(f"Fetching weather for '{city}'")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                WEATHER_URL,
                params={"appid": API_KEY, "q": city, "units": "metric"},
            )
    except httpx.RequestError as exc:
        logger.error(f"Weather service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Weather service is unreachable"
        ) from exc

    if resp.status_code == 404:
        logger.warning(f"Weather data unavailable for '{city}'")
        raise HTTPException(
            status_code=400, detail=f"Weather data unavailable for '{city}'"
        )
    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.error(f"Weather service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Weather service is unreachable"
        ) from exc

    data = resp.json()
    temp = data['main']['temp']
    humidity = data['main']['humidity']
    condition = data['weather'][0]['description']
    wind_speed = data['wind']['speed']
    return (
        f"Weather in {city}: temperature is {temp}°C, "
        f"condition: {condition}, humidity is {humidity}%, "
        f"wind speed is {wind_speed} m/s"
    )

import os

import httpx
from fastapi import HTTPException

from loggers.logger_req import logger

FIXER_URL = "http://data.fixer.io/api/latest"
API_KEY = os.environ.get('FIXER_API_KEY')

if not API_KEY:
    raise RuntimeError("FIXER_API_KEY is not set")


async def get_exchange_rate(code_from: str, code_to: str) -> float:
    logger.debug(f"Fetching exchange rate {code_from}->{code_to}")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                FIXER_URL,
                params={"access_key": API_KEY, "symbols": f"{code_from},{code_to}"},
            )
    except httpx.RequestError as exc:
        logger.error(f"Currency service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Currency service is unreachable"
        ) from exc

    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.error(f"Currency service unreachable: {exc}")
        raise HTTPException(
            status_code=502, detail="Currency service is unreachable"
        ) from exc
    data = resp.json()

    rates = data.get("rates", {})
    if not data.get("success", False) or code_from not in rates or code_to not in rates:
        logger.warning(f"Exchange rate unavailable for {code_from}->{code_to}")
        raise HTTPException(
            status_code=400,
            detail=f"Exchange rate unavailable for {code_from}->{code_to}",
        )

    return rates[code_to] / rates[code_from]

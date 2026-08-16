import json

from starlette.requests import Request
from starlette.responses import JSONResponse

from loggers.logger_req import logger

TRAVEL_INFO_PATH = "/travel/info"

OPTIONAL_FIELDS_BY_FLAG = {
    "iscapital": ["capital_to"],
    "isweather": ["weather"],
    "iscurrency": [
        "currency_code_from",
        "currency_code_to",
        "currency_name_from",
        "currency_name_to",
        "exchange_rate",
    ],
}


async def travel_response_validation_middleware(request: Request, call_next):
    response = await call_next(request)

    if request.url.path != TRAVEL_INFO_PATH or response.status_code >= 400:
        return response

    flags = getattr(request.state, "travel_flags", None)
    if flags is None:
        return response

    body = b"".join([chunk async for chunk in response.body_iterator])
    data = json.loads(body)

    for flag_name, fields in OPTIONAL_FIELDS_BY_FLAG.items():
        flag_value = flags[flag_name]
        for field in fields:
            if not flag_value:
                data.pop(field, None)
                continue
            if field not in data or data[field] is None:
                logger.error(
                    f"Contract violation: field '{field}' missing "
                    f"while flag '{flag_name}' is true"
                )
                return JSONResponse(
                    status_code=500,
                    content={"detail": f"Missing expected field: {field}"},
                )

    return JSONResponse(status_code=response.status_code, content=data)

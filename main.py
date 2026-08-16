from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse

from middlewares.logging_middleware import logging_middleware
from middlewares.response_validation import travel_response_validation_middleware
from routers.travel_routes import router

app = FastAPI()

# Starlette runs the FIRST-registered middleware outermost: it must see the
# FINAL response, so logging is added before (outside) the validation
# middleware that can still rewrite the status code to 500.
app.middleware("http")(logging_middleware)
app.middleware("http")(travel_response_validation_middleware)


@app.exception_handler(RequestValidationError)
def request_validation_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors(), "body": exc.body},
    )


app.include_router(router)

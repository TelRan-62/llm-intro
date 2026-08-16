from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse

from middlewares.logging_middleware import logging_middleware
from middlewares.response_validation import travel_response_validation_middleware
from routers.travel_routes import router

app = FastAPI()

# Starlette's add_middleware() inserts at the front of the middleware list,
# so the LAST-registered middleware ends up outermost and sees the final response.
# We register validation first, then logging (last) so logging observes the
# final response after validation has rewritten status codes or stripped fields.
app.middleware("http")(travel_response_validation_middleware)
app.middleware("http")(logging_middleware)


@app.exception_handler(RequestValidationError)
def request_validation_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors(), "body": exc.body},
    )


app.include_router(router)

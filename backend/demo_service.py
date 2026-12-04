"""Internal Compose service for local monitoring demos."""
from os import environ

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

class Availability(BaseModel):
    available: bool


def create_service(service: str):
    app = FastAPI()
    app.state.available = True

    @app.get("/health")
    async def health():
        available = app.state.available
        return JSONResponse(
            {"service": service, "status": "operational" if available else "unavailable"},
            status_code=200 if available else 503,
        )

    @app.put("/demo/availability")
    async def set_availability(state: Availability):
        app.state.available = state.available
        return {"service": service, "available": state.available}

    return app


if "DEMO_SERVICE_ID" in environ:
    app = create_service(environ["DEMO_SERVICE_ID"])

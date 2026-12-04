from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from main import app as api

public = Path(__file__).parent / "public"
app = FastAPI(lifespan=api.router.lifespan_context, docs_url=None, openapi_url=None)
app.mount("/assets/", StaticFiles(directory=public / "assets"), name="assets")


@app.get("/")
async def index():
    return FileResponse(public / "index.html")


@app.middleware("http")
async def route_pages(request, call_next):
    path = request.url.path
    if request.method == "GET" and not path.startswith(("/api/", "/assets/")) and path != "/health":
        return FileResponse(public / "index.html")
    return await call_next(request)


app.mount("/", api)

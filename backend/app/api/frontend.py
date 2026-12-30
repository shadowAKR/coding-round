from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import ROOT
from app.core.exceptions import NotFound

DIST: Path = ROOT / "frontend" / "dist"


def serve_frontend(app: FastAPI) -> None:
    """Serve the built screens on the same address as the API. In development Vite does this."""
    if not DIST.is_dir():
        return
    app.mount("/assets", StaticFiles(directory=DIST / "assets"))

    @app.get("/favicon.svg", include_in_schema=False)
    async def favicon() -> FileResponse:
        return FileResponse(DIST / "favicon.svg")

    @app.get("/{path:path}", include_in_schema=False)
    async def page(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise NotFound("This address does not exist.")
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})

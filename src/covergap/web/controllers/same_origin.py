"""Stops other websites from using the local app, for example to start a paid analysis."""

from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from covergap.helpers.errors import AppError

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def from_other_site(request: Request) -> bool:
    site = request.headers.get("sec-fetch-site")
    if site:  # every current browser sends it, and a page cannot change it
        return site not in ("same-origin", "none")
    origin = request.headers.get("origin")
    return origin is not None and urlsplit(origin).netloc != request.headers.get("host")


def block_other_sites(app: FastAPI) -> None:
    @app.middleware("http")
    async def check(request: Request, call_next):
        if request.method not in SAFE_METHODS and from_other_site(request):
            error = AppError("other_site", "Requests from other sites are refused")
            return JSONResponse(error.payload(), 403)
        return await call_next(request)

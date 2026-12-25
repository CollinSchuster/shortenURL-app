"""The URL shortener's HTTP API."""

import os
import secrets
import string
from typing import Annotated

import redis
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import AfterValidator, BaseModel, HttpUrl

from shortener.faults import Faults
from shortener.metrics import add_metrics
from shortener.store import MemoryStore, RedisStore, Store

# Longer than fixed paths such as /healthz, so a code can never be hidden behind one.
CODE_LENGTH = 8
CODE_ALPHABET = string.ascii_letters + string.digits
MAX_CODE_ATTEMPTS = 5


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


class LinkRequest(BaseModel):
    url: Annotated[HttpUrl, AfterValidator(str)]


class Link(BaseModel):
    code: str
    url: str
    short_url: str


def create_app(
    store: Store, public_base_url: str | None = None, faults: Faults | None = None
) -> FastAPI:
    faulty = [Depends((faults or Faults()).inject)]
    app = FastAPI(title="URL shortener")

    @app.exception_handler(redis.RedisError)
    def store_unavailable(request: Request, error: redis.RedisError) -> JSONResponse:
        """503 tells callers that the problem is temporary, unlike 500."""
        return JSONResponse(
            {"detail": "Link store is unreachable"}, 503, headers={"Retry-After": "5"}
        )

    # Fixed paths are registered before /{code}, which would otherwise match them.
    add_metrics(app)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        """Is the process alive? Ignores Redis, because a restart would not fix Redis."""
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz() -> dict[str, str]:
        """Can this copy serve traffic right now?"""
        if not store.is_healthy():
            raise HTTPException(503, "Link store is unreachable")
        return {"status": "ready"}

    @app.post("/links", status_code=201, dependencies=faulty)
    def create_link(body: LinkRequest, request: Request) -> Link:
        for _ in range(MAX_CODE_ATTEMPTS):
            code = new_code()
            if store.add(code, body.url):
                base = (public_base_url or str(request.base_url)).rstrip("/")
                return Link(code=code, url=body.url, short_url=f"{base}/{code}")
        raise HTTPException(503, "Could not create a short link, please try again")

    @app.get("/{code}", dependencies=faulty)
    def follow_link(code: str) -> RedirectResponse:
        url = store.get(code)
        if url is None:
            raise HTTPException(404, "Short link not found")
        return RedirectResponse(url)

    return app


def app_from_env() -> FastAPI:
    """Build the app from environment variables. This is what the container runs."""
    redis_url = os.environ.get("REDIS_URL")
    if redis_url:
        # Short timeouts make a Redis outage show up in /readyz instead of hanging requests.
        client = redis.Redis.from_url(
            redis_url, decode_responses=True, socket_timeout=1, socket_connect_timeout=1
        )
        store: Store = RedisStore(client)
    else:
        store = MemoryStore()
    faults = Faults(
        error_rate=float(os.environ.get("FAULT_ERROR_RATE", 0)),
        latency_ms=float(os.environ.get("FAULT_LATENCY_MS", 0)),
    )
    return create_app(store, os.environ.get("PUBLIC_BASE_URL"), faults)

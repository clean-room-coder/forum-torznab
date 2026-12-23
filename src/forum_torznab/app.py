"""FastAPI application: `/api` (Torznab) and `/health`."""

import hmac
import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import PlainTextResponse

from forum_torznab import __version__, torznab
from forum_torznab.config import Settings
from forum_torznab.releases import matches_episode, split_query
from forum_torznab.site import ForumSite, UpstreamError, build_client

SEARCH_FUNCTIONS = ("search", "movie", "tvsearch")

settings = Settings()
logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the shared HTTP client on startup and close it on shutdown."""
    log.info("upstream=%s, max_topics=%d", settings.site_url, settings.max_topics)
    if not settings.api_key:
        log.warning("no API_KEY set: anyone who can reach this port can search")
    async with build_client(settings) as client:
        app.state.site = ForumSite(settings, client)
        try:
            yield
        finally:
            await app.state.site.aclose()


app = FastAPI(
    title="forum-torznab",
    version=__version__,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


def _xml(body: bytes, status: int = 200) -> Response:
    return Response(body, status_code=status, media_type="application/xml; charset=utf-8")


def _categories(value: str) -> set[int]:
    return {int(part) for part in value.split(",") if part.strip().isdecimal()}


@app.get("/health", response_class=PlainTextResponse)
async def health() -> str:
    """Liveness probe used by the container healthcheck."""
    return "ok"


@app.get("/api")
@app.get("/api/", include_in_schema=False)
async def api(request: Request) -> Response:
    """Torznab endpoint: capabilities and searches, answered as XML."""
    params = request.query_params
    if settings.api_key and not hmac.compare_digest(
        params.get("apikey", "").encode(), settings.api_key.get_secret_value().encode()
    ):
        return _xml(torznab.error(100, "invalid api key"), 401)

    function = params.get("t", "search")
    if function == "caps":
        return _xml(torznab.caps())
    if function not in SEARCH_FUNCTIONS:
        return _xml(torznab.error(202, f"no such function: {function[:40]}"))

    try:
        offset = max(0, int(params.get("offset", "0")))
        limit = max(1, min(int(params.get("limit", "100")), torznab.MAX_LIMIT))
    except ValueError:
        return _xml(torznab.error(201, "bad offset/limit"))

    query, season, episode = split_query(
        params.get("q", "")[:200], params.get("season", ""), params.get("ep", "")
    )
    started = time.perf_counter()
    try:
        releases = await request.app.state.site.find(query)
    except UpstreamError as exc:
        log.error("upstream error for q=%r: %s", query, exc)
        return _xml(torznab.error(900, f"upstream error: {exc}"))

    wanted = _categories(params.get("cat", ""))
    releases = [
        r
        for r in releases
        if matches_episode(r, season, episode) and (not wanted or wanted & set(r.categories))
    ]
    # Never log the full URL: it carries the API key.
    log.info(
        "t=%s q=%r season=%s ep=%s -> %d results in %.0f ms",
        function[:10],
        query,
        season,
        episode,
        len(releases),
        (time.perf_counter() - started) * 1000,
    )
    return _xml(
        torznab.results(
            releases,
            site_url=settings.site_url,
            offset=offset,
            limit=limit,
            seeders=settings.seeders,
        )
    )

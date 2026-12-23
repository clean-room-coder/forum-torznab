"""Access to the site's search API and topic pages.

Speed comes from four things, in order of importance:

1. Asking for a topic's final URL, so the site does not answer with a slow redirect first.
2. Fetching topic pages concurrently over kept-alive connections.
3. Sharing one upstream request between identical concurrent searches.
4. Caching topic pages and search results.
"""

import asyncio
import html
import logging
import re
import time
from collections import OrderedDict
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from functools import partial
from typing import Any

import httpx

from forum_torznab.config import Settings
from forum_torznab.releases import Magnet, Release, categories_for, normalise_title, parse_magnets

log = logging.getLogger(__name__)

# Long enough to reuse connections between searches and skip new TLS handshakes.
KEEPALIVE_SECONDS = 120
EMPTY_TOPIC_TTL = 120

_TRAILING_YEAR_RE = re.compile(r"\s+\(?(19|20)\d{2}\)?$")
_SLUG_DROP_RE = re.compile(r"[^\w\s-]")
# ASCII whitespace only: the site keeps non-breaking spaces in its URLs.
_SLUG_SEPARATOR_RE = re.compile(r"[ \t\r\n-]+")


class UpstreamError(Exception):
    """The site could not be reached or returned something unusable."""


def slugify(title: str) -> str:
    """The URL slug the forum software derives from a topic title."""
    text = _SLUG_DROP_RE.sub("", html.unescape(title).lower())
    return _SLUG_SEPARATOR_RE.sub("-", text).strip("-") or "x"


class TTLCache[K, V]:
    """Small bounded cache. Only used from the event loop, so it needs no lock."""

    def __init__(self, ttl: float, max_size: int) -> None:
        """Keep at most `max_size` entries, each for up to `ttl` seconds."""
        self.ttl = ttl
        self.max_size = max_size
        self._data: OrderedDict[K, tuple[float, V]] = OrderedDict()

    def get(self, key: K) -> V | None:
        """Return the cached value, or None if it is absent or expired."""
        item = self._data.get(key)
        if item is None or time.monotonic() >= item[0]:
            self._data.pop(key, None)
            return None
        return item[1]

    def set(self, key: K, value: V, ttl: float | None = None) -> None:
        """Store a value; `ttl` can shorten, but not extend, the default."""
        ttl = self.ttl if ttl is None else min(ttl, self.ttl)
        if ttl <= 0:
            return
        self._data[key] = (time.monotonic() + ttl, value)
        self._data.move_to_end(key)
        while len(self._data) > self.max_size:
            self._data.popitem(last=False)


class SingleFlight[K, V]:
    """Concurrent requests for the same key share one task."""

    def __init__(self) -> None:
        """Start with no tasks in flight."""
        self._tasks: dict[K, asyncio.Task[V]] = {}

    def start(self, key: K, factory: Callable[[], Coroutine[Any, Any, V]]) -> asyncio.Task[V]:
        """Return the running task for `key`, creating it if needed."""
        task = self._tasks.get(key)
        if task is None:
            task = self._tasks[key] = asyncio.create_task(factory())
            task.add_done_callback(partial(self._finished, key))
        return task

    def _finished(self, key: K, task: asyncio.Task[V]) -> None:
        self._tasks.pop(key, None)
        if not task.cancelled():
            task.exception()  # mark as retrieved even if every caller has gone away

    async def cancel(self) -> None:
        """Cancel all running tasks and wait for them to finish."""
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def build_client(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> httpx.AsyncClient:
    # trust_env=False: HTTP_PROXY and friends are ignored. Route traffic at the network
    # level instead (VPN container, host VPN, router).
    """Create the HTTP client used for all requests to the site."""
    return httpx.AsyncClient(
        headers={"User-Agent": settings.user_agent},
        timeout=httpx.Timeout(settings.request_timeout, connect=min(10, settings.request_timeout)),
        limits=httpx.Limits(
            max_connections=settings.concurrency,
            max_keepalive_connections=settings.concurrency,
            keepalive_expiry=KEEPALIVE_SECONDS,
        ),
        follow_redirects=True,
        max_redirects=5,
        trust_env=False,
        transport=transport,
    )


class ForumSite:
    """Searches the site and turns its topics into releases."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient) -> None:
        """Set up caches, request limits and request sharing."""
        self.settings = settings
        self.client = client
        self._slots = asyncio.Semaphore(settings.concurrency)
        self._topics: TTLCache[int, list[Magnet]] = TTLCache(settings.cache_ttl, 500)
        self._searches: TTLCache[str, list[Release]] = TTLCache(settings.search_cache_ttl, 200)
        # Where redirects led, for titles whose URL cannot be derived (edited after posting).
        self._urls: TTLCache[int, str] = TTLCache(float("inf"), 5000)
        self._topic_flight: SingleFlight[int, list[Magnet]] = SingleFlight()
        self._search_flight: SingleFlight[str, list[Release]] = SingleFlight()

    async def aclose(self) -> None:
        """Stop background fetches. Call before closing the HTTP client."""
        await self._search_flight.cancel()
        await self._topic_flight.cancel()

    def topic_url(self, tid: int, title: str) -> str:
        """Return the URL of a topic page, preferring one a redirect revealed."""
        return self._urls.get(tid) or (
            f"{self.settings.site_url}index.php?/forums/topic/{tid}-{slugify(title)}/"
        )

    async def _get(self, url: str, params: dict[str, str | int] | None = None) -> httpx.Response:
        retried = False
        while True:
            try:
                async with self._slots:
                    response = await self.client.get(url, params=params)
                response.raise_for_status()
                return response
            except httpx.HTTPStatusError as exc:
                raise UpstreamError(f"HTTP {exc.response.status_code}") from exc
            except (httpx.NetworkError, httpx.RemoteProtocolError) as exc:
                # Usually a kept-alive connection the server has since closed.
                if retried:
                    raise UpstreamError(type(exc).__name__) from exc
                retried = True
            except httpx.HTTPError as exc:
                raise UpstreamError(type(exc).__name__) from exc

    async def search_topics(self, query: str) -> list[dict]:
        """Return topic records (tid, title, date, views), newest first."""
        response = await self._get(
            self.settings.site_url + "search/api/search.php",
            params={
                "q": query,
                "priority": 1,
                "sort": "date_desc",
                "page": 1,
                "per_page": self.settings.max_topics,
            },
        )
        try:
            results = response.json()["results"]
        except (ValueError, KeyError, TypeError) as exc:
            raise UpstreamError("search API did not return results (blocked or changed?)") from exc
        if not isinstance(results, list):
            raise UpstreamError("search API returned an unexpected format")
        return [t for t in results if isinstance(t, dict) and str(t.get("tid", "")).isdecimal()]

    async def topic_magnets(self, tid: int, title: str) -> list[Magnet]:
        """Return the magnet links of one topic, from cache if possible."""
        if (cached := self._topics.get(tid)) is not None:
            return cached
        response = await self._get(self.topic_url(tid, title))
        if response.history:
            self._urls.set(tid, str(response.url))
        magnets = parse_magnets(response.text)
        # An empty page may be a challenge page, so it is only remembered briefly.
        self._topics.set(tid, magnets, None if magnets else EMPTY_TOPIC_TTL)
        return magnets

    async def releases(self, query: str) -> list[Release]:
        """Expand every topic matching `query` into one release per magnet."""
        if (cached := self._searches.get(query)) is not None:
            return cached
        return await asyncio.shield(self._search_flight.start(query, partial(self._search, query)))

    async def _search(self, query: str) -> list[Release]:
        topics = await self.search_topics(query)
        if not topics:
            return []
        tasks = [
            self._topic_flight.start(
                int(t["tid"]),
                partial(self.topic_magnets, int(t["tid"]), str(t.get("title") or "")),
            )
            for t in topics
        ]
        # Unfinished pages are not cancelled: they fill the cache for the next search.
        done, _ = await asyncio.wait(tasks, timeout=self.settings.search_timeout)

        releases: dict[str, Release] = {}
        failures = 0
        for topic, task in zip(topics, tasks, strict=True):
            error = task.exception() if task in done else UpstreamError("still loading")
            if isinstance(error, UpstreamError):  # one broken topic must not fail the search
                log.warning("topic %s failed: %s", topic["tid"], error)
                failures += 1
                continue
            for magnet in task.result():  # re-raises anything unexpected
                if magnet.infohash not in releases:
                    releases[magnet.infohash] = self._release(topic, magnet)

        if failures == len(topics):
            raise UpstreamError("every topic page failed")
        result = list(releases.values())
        if not failures:
            self._searches.set(query, result)
        return result

    async def find(self, query: str) -> list[Release]:
        """Search with fallbacks. An empty query is Prowlarr's "Test" and RSS sync."""
        if not query:
            # The site returns nothing for an empty query, so search by year.
            year = datetime.now(UTC).year
            return await self.releases(str(year)) or await self.releases(str(year - 1))
        results = await self.releases(query)
        without_year = _TRAILING_YEAR_RE.sub("", query)
        if not results and without_year != query:
            results = await self.releases(without_year)
        return results

    def _release(self, topic: dict, magnet: Magnet) -> Release:
        tid = int(topic["tid"])
        fallback = html.unescape(str(topic.get("title") or magnet.infohash))
        title, episodes = normalise_title(magnet.name, fallback)
        return Release(
            infohash=magnet.infohash,
            magnet=magnet.uri,
            title=title,
            size=magnet.size,
            date=_to_int(topic.get("date")),
            views=_to_int(topic.get("views")),
            details=self.topic_url(tid, str(topic.get("title") or "")),
            categories=categories_for(title, episodes),
            episodes=episodes,
        )


def _to_int(value: object) -> int:
    try:
        return int(value or 0)
    except TypeError, ValueError:
        return 0

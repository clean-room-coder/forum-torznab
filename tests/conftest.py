"""A fake site, so tests never touch the network."""

import os

import httpx
import pytest

from forum_torznab.config import Settings

os.environ.setdefault("SITE_URL", "https://site.invalid")


def magnet(infohash: str, name: str, size: int | None = None) -> str:
    size_part = f"&amp;xl={size}" if size else ""
    return f'<a href="magnet:?xt=urn:btih:{infohash}&amp;dn={name}{size_part}">get</a>'


HASH_UHD = "a" * 40
HASH_HD = "b" * 40
HASH_EPISODES = "c" * 40

PAGES = {
    1: magnet(HASH_UHD, "www.Example.org - Big Film (2026) Tamil 4K HDRip.mkv", 9_000_000_000)
    + magnet(HASH_HD, "www.Example.org - Big Film (2026) Tamil 1080p HDRip - 2.5GB.mkv"),
    2: magnet(HASH_EPISODES, "www.Example.org - Some Show S01 EP (01-08) 720p HDRip", 3_000),
}
TOPICS = [
    {"tid": 1, "title": "Big Film (2026)", "date": 1_790_000_000, "views": 42},
    {"tid": 2, "title": "Some Show S01", "date": "1780000000", "views": None},
]


class FakeSite:
    def __init__(self) -> None:
        self.requests: list[httpx.URL] = []
        self.topics = TOPICS
        self.pages = dict(PAGES)
        self.search_response: httpx.Response | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url)
        if request.url.path == "/search/api/search.php":
            return self.search_response or httpx.Response(200, json={"results": self.topics})
        tid = int(str(request.url).split("/topic/")[1].split("-")[0])
        if tid not in self.pages:
            return httpx.Response(500)
        return httpx.Response(200, text=self.pages[tid])

    @property
    def queries(self) -> list[str]:
        return [url.params["q"] for url in self.requests if url.path.endswith("search.php")]


@pytest.fixture
def site() -> FakeSite:
    return FakeSite()


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, site_url="https://site.invalid")

"""Speed-related behaviour of the site client."""

import asyncio

import httpx
import pytest

from conftest import HASH_EPISODES, HASH_HD, HASH_UHD
from forum_torznab.config import Settings
from forum_torznab.site import ForumSite, build_client, slugify


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("G.O.A.T (2026) [4K - AVC / HEVC]", "goat-2026-4k-avc-hevc"),
        ("Film - (DD+5.1 - 640Kbps) &amp; ESub", "film-dd51-640kbps-esub"),
        ("Film 666 (2022)\xa0BluRay", "film-666-2022\xa0bluray"),
        ("()", "x"),
    ],
)
def test_slugify(title, slug):
    assert slugify(title) == slug


def run(settings, handler, scenario):
    """Run `scenario(ForumSite)` against a fake site."""

    async def main():
        async with build_client(settings, httpx.MockTransport(handler)) as client:
            site_client = ForumSite(settings, client)
            try:
                return await scenario(site_client)
            finally:
                await site_client.aclose()

    return asyncio.run(main())


def hashes(releases):
    return [release.infohash for release in releases]


def test_topic_pages_are_requested_by_their_final_url(settings, site):
    run(settings, site, lambda t: t.releases("film"))
    assert str(site.requests[1]) == "https://site.invalid/index.php?/forums/topic/1-big-film-2026/"


def test_redirect_target_is_remembered(site):
    settings = Settings(_env_file=None, site_url="https://site.invalid", cache_ttl=0)
    renamed = "https://site.invalid/index.php?/forums/topic/1-old-title/"

    def handler(request):
        if "1-big-film-2026" in str(request.url):
            site.requests.append(request.url)
            return httpx.Response(301, headers={"Location": renamed})
        return site(request)

    async def scenario(site_client):
        await site_client.topic_magnets(1, "Big Film (2026)")
        site.requests.clear()
        await site_client.topic_magnets(1, "Big Film (2026)")

    run(settings, handler, scenario)
    assert [str(url) for url in site.requests] == [renamed]


def test_concurrent_identical_searches_hit_the_site_once(settings, site):
    async def scenario(site_client):
        return await asyncio.gather(*(site_client.releases("film") for _ in range(5)))

    results = run(settings, site, scenario)
    assert all(hashes(r) == [HASH_UHD, HASH_HD, HASH_EPISODES] for r in results)
    assert len(site.requests) == 3  # one search and two topic pages


def test_slow_topic_is_skipped_then_served_from_cache(site):
    settings = Settings(_env_file=None, site_url="https://site.invalid", search_timeout=0.05)

    async def scenario(site_client):
        release = asyncio.Event()

        async def handler(request):
            if "/topic/2-" in str(request.url):
                await release.wait()
            return site(request)

        site_client.client._transport = httpx.MockTransport(handler)
        first = await site_client.releases("film")
        release.set()
        await asyncio.sleep(0.05)
        return first, await site_client.releases("film")

    first, second = run(settings, site, scenario)
    assert hashes(first) == [HASH_UHD, HASH_HD]
    assert hashes(second) == [HASH_UHD, HASH_HD, HASH_EPISODES]
    assert len([u for u in site.requests if "/topic/2-" in str(u)]) == 1


def test_dropped_connection_is_retried_once(settings, site):
    drops = [httpx.RemoteProtocolError("server closed the connection")]

    def handler(request):
        if drops:
            raise drops.pop()
        return site(request)

    releases = run(settings, handler, lambda t: t.releases("film"))
    assert len(releases) == 3

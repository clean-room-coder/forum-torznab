import xml.etree.ElementTree as ET

import httpx
import pytest
from fastapi.testclient import TestClient

import forum_torznab.app as service
from conftest import HASH_EPISODES, HASH_HD, HASH_UHD
from forum_torznab.config import Settings
from forum_torznab.site import build_client

NS = {"torznab": "http://torznab.com/schemas/2015/feed"}


def use(monkeypatch, settings, site):
    """Point the app at these settings and at the fake site."""
    monkeypatch.setattr(service, "settings", settings)
    monkeypatch.setattr(
        service, "build_client", lambda s: build_client(s, httpx.MockTransport(site))
    )


@pytest.fixture
def client(monkeypatch, settings, site):
    use(monkeypatch, settings, site)
    with TestClient(service.app) as test_client:
        yield test_client


def get(client, **params):
    response = client.get("/api", params=params)
    return response, ET.fromstring(response.content)


def hashes(root):
    return [item.findtext("guid") for item in root.iter("item")]


def test_health(client):
    assert client.get("/health").text == "ok"


def test_caps(client, site):
    _, root = get(client, t="caps")
    tv = root.find("searching/tv-search")
    assert tv.get("supportedParams") == "q,season,ep"
    assert [c.get("id") for c in root.find("categories")] == ["2000", "5000"]
    assert not site.requests


def test_search_returns_one_item_per_magnet(client, site):
    response, root = get(client, q="film")
    assert response.headers["content-type"].startswith("application/xml")
    assert hashes(root) == [HASH_UHD, HASH_HD, HASH_EPISODES]
    item = root.find("channel/item")
    attrs = {a.get("name"): a.get("value") for a in item.findall("torznab:attr", NS)}
    assert item.findtext("title") == "Big Film (2026) Tamil 2160p HDRip"
    assert item.findtext("size") == "9000000000"
    assert attrs["infohash"] == HASH_UHD
    assert attrs["magneturl"].startswith("magnet:?xt=urn:btih:")
    assert attrs["grabs"] == "42"


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"cat": "5000"}, [HASH_EPISODES]),
        ({"cat": "2045"}, [HASH_UHD]),
        ({"cat": "2000,2040"}, [HASH_UHD, HASH_HD]),
        ({"cat": "7000"}, []),
        ({"t": "tvsearch", "season": "1", "ep": "5"}, [HASH_EPISODES]),
        ({"t": "tvsearch", "season": "1", "ep": "9"}, []),
        ({"t": "tvsearch", "season": "2"}, []),
    ],
)
def test_filters(client, params, expected):
    _, root = get(client, **({"q": "show"} | params))
    assert hashes(root) == expected


def test_episode_numbers_are_not_sent_upstream(client, site):
    get(client, q="Some Show S01E02")
    assert site.queries == ["Some Show"]


def test_paging_and_search_cache(client, site):
    _, root = get(client, q="film", offset="1", limit="1")
    assert hashes(root) == [HASH_HD]
    assert root.find("channel/torznab:response", NS).get("total") == "3"
    get(client, q="film")
    assert site.queries == ["film"]


def test_year_is_dropped_when_it_finds_nothing(client, site):
    site.topics = []
    get(client, q="Big Film 2026")
    assert site.queries == ["Big Film 2026", "Big Film"]


def test_one_broken_topic_does_not_fail_the_search(client, site):
    del site.pages[2]
    _, root = get(client, q="film")
    assert hashes(root) == [HASH_UHD, HASH_HD]


@pytest.mark.parametrize(
    "broken",
    [httpx.Response(503), httpx.Response(200, text="<html>challenge</html>")],
)
def test_upstream_failure_is_reported(client, site, broken):
    site.search_response = broken
    _, root = get(client, q="film")
    assert root.tag == "error"
    assert root.get("code") == "900"


def test_all_topics_failing_is_an_error(client, site):
    site.pages.clear()
    _, root = get(client, q="film")
    assert root.get("code") == "900"


@pytest.mark.parametrize(("params", "code"), [({"t": "music"}, "202"), ({"offset": "x"}, "201")])
def test_bad_requests(client, params, code):
    _, root = get(client, **params)
    assert root.get("code") == code


def test_api_key(monkeypatch, site):
    use(monkeypatch, Settings(_env_file=None, api_key="s3cret"), site)
    with TestClient(service.app) as client:
        for params in ({"t": "caps"}, {"t": "caps", "apikey": "wrông"}):
            response, root = get(client, **params)
            assert (response.status_code, root.get("code")) == (401, "100")
        assert get(client, t="caps", apikey="s3cret")[0].status_code == 200

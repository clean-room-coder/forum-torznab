import pytest

from forum_torznab.releases import (
    Episodes,
    categories_for,
    normalise_title,
    parse_magnets,
    split_query,
)


@pytest.mark.parametrize(
    ("name", "title", "episodes"),
    [
        ("www.Example.org - Film (2026) 4K.mkv", "Film (2026) 2160p", None),
        ("Show S01 EP (01-08) 720p", "Show S01E01-E08 720p", Episodes(1, 1, 8)),
        ("Show S01 E(01-08)", "Show S01E01-E08", Episodes(1, 1, 8)),
        ("Show S01 (EP 01-08) HDRip", "Show S01E01-E08 HDRip", Episodes(1, 1, 8)),
        ("Show S2 EP05 (2026)", "Show S02E05 (2026)", Episodes(2, 5)),
        ("Show S01E05 1080p", "Show S01E05 1080p", Episodes(1, 5)),
        ("Show S01 COMPLETE", "Show S01 COMPLETE", Episodes(1)),
        ("Film S01EXTRA", "Film S01EXTRA", None),
    ],
)
def test_normalise_title(name, title, episodes):
    assert normalise_title(name, "fallback") == (title, episodes)


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Film 2160p", (2045, 2000)),
        ("Film 720p", (2040, 2000)),
        ("Film HDRip", (2030, 2000)),
        ("Show S01 1080p", (5040, 5000)),
        ("Show EP (01-04) HDRip", (5030, 5000)),
    ],
)
def test_categories(title, expected):
    normalised, episodes = normalise_title(title, "")
    assert categories_for(normalised, episodes) == expected


def test_split_query():
    assert split_query("Some  Show S01E05") == ("Some Show", 1, 5)
    assert split_query("Some Show", "2", "") == ("Some Show", 2, None)
    assert split_query("Daily Show", "2026", "12/24") == ("Daily Show", 2026, None)


def test_parse_magnets_skips_duplicates_and_bad_hashes():
    link = f'<a href="magnet:?xt=urn:btih:{"A" * 40}&amp;dn=Film+700MB">x</a>'
    bad = '<a href="magnet:?xt=urn:btih:nothex&amp;dn=Bad">x</a>'
    [found] = parse_magnets(link + link + bad)
    assert found.infohash == "a" * 40
    assert found.size == 700 * 1024**2  # read from the name when xl= is missing

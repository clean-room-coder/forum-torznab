"""Torznab XML documents (capabilities, results, errors)."""

import re
import xml.etree.ElementTree as ET
from email.utils import formatdate

from forum_torznab import releases as cat
from forum_torznab.releases import Release

NAMESPACE = "http://torznab.com/schemas/2015/feed"
ET.register_namespace("torznab", NAMESPACE)

MAX_LIMIT = 100
CATEGORIES = (
    (cat.MOVIES, "Movies", ((cat.MOVIES_SD, "SD"), (cat.MOVIES_HD, "HD"), (cat.MOVIES_UHD, "UHD"))),
    (cat.TV, "TV", ((cat.TV_SD, "SD"), (cat.TV_HD, "HD"), (cat.TV_UHD, "UHD"))),
)
# Characters XML 1.0 cannot represent; one of them would make the whole feed unparsable.
_ILLEGAL_XML_RE = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def _clean(value: object) -> str:
    return _ILLEGAL_XML_RE.sub("", str(value))


def _render(root: ET.Element) -> bytes:
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="utf-8")


def caps() -> bytes:
    """Capabilities document: search modes, limits and categories."""
    root = ET.Element("caps")
    ET.SubElement(root, "server", title="Forum Torznab")
    ET.SubElement(root, "limits", max=str(MAX_LIMIT), default=str(MAX_LIMIT))
    searching = ET.SubElement(root, "searching")
    for mode, params in (("search", "q"), ("tv-search", "q,season,ep"), ("movie-search", "q")):
        ET.SubElement(searching, mode, available="yes", supportedParams=params)
    categories = ET.SubElement(root, "categories")
    for parent_id, parent_name, subcategories in CATEGORIES:
        parent = ET.SubElement(categories, "category", id=str(parent_id), name=parent_name)
        for sub_id, sub_name in subcategories:
            ET.SubElement(parent, "subcat", id=str(sub_id), name=f"{parent_name}/{sub_name}")
    return _render(root)


def results(
    releases: list[Release], *, site_url: str, offset: int, limit: int, seeders: int
) -> bytes:
    """RSS feed holding the requested page of releases."""
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Forum Torznab"
    ET.SubElement(channel, "link").text = site_url
    ET.SubElement(channel, "description").text = "Forum Torznab adapter"
    ET.SubElement(channel, f"{{{NAMESPACE}}}response", offset=str(offset), total=str(len(releases)))
    for release in releases[offset : offset + limit]:
        _add_item(channel, release, seeders)
    return _render(rss)


def _add_item(channel: ET.Element, release: Release, seeders: int) -> None:
    item = ET.SubElement(channel, "item")
    magnet = _clean(release.magnet)
    for tag, value in (
        ("title", release.title),
        ("guid", release.infohash),
        ("link", magnet),
        ("comments", release.details),
        ("pubDate", formatdate(release.date, usegmt=True)),
        ("size", release.size),
    ):
        ET.SubElement(item, tag).text = _clean(value)
    ET.SubElement(
        item, "enclosure", url=magnet, length=str(release.size), type="application/x-bittorrent"
    )
    attributes = [("category", category) for category in release.categories]
    attributes += [
        ("size", release.size),
        ("infohash", release.infohash),
        ("magneturl", magnet),
        ("seeders", seeders),  # the site publishes no swarm statistics
        ("peers", seeders + 1),
        ("grabs", release.views),
        ("downloadvolumefactor", 1),
        ("uploadvolumefactor", 1),
    ]
    if release.episodes:
        attributes.append(("season", release.episodes.season))
        if release.episodes.first is not None and release.episodes.last is None:
            attributes.append(("episode", release.episodes.first))
    for name, value in attributes:
        ET.SubElement(item, f"{{{NAMESPACE}}}attr", name=name, value=str(value))


def error(code: int, description: str) -> bytes:
    """Torznab error document."""
    return _render(ET.Element("error", code=str(code), description=_clean(description)))

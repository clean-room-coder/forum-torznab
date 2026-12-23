"""Pure parsing: magnets, release titles, sizes, episodes and categories (no I/O)."""

import html
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

MOVIES, MOVIES_SD, MOVIES_HD, MOVIES_UHD = 2000, 2030, 2040, 2045
TV, TV_SD, TV_HD, TV_UHD = 5000, 5030, 5040, 5045

_MAGNET_RE = re.compile(r'href="(magnet:\?xt=urn:btih:[^"]+)"')
_HASH_RE = re.compile(r"[0-9a-fA-F]{40}")
_NAME_PREFIX_RE = re.compile(r"^\s*www\.[\w-]+\.[a-z]+\s*-\s*", re.I)  # uploader site tag
_NAME_EXT_RE = re.compile(r"\.(mkv|mp4|avi)$", re.I)
_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(TB|GB|MB)\b", re.I)
_UNITS = {"MB": 1024**2, "GB": 1024**3, "TB": 1024**4}

# S01 | S01E05 | S01 EP05 | S01 EP (01-08) | S01 (EP 01-08) | S01E01-E08
_SEASON_RE = re.compile(
    r"\bS(?P<season>\d{1,2})"
    r"(?:\s*\(?\s*EP?\s*\(?\s*(?P<first>\d{1,4})"
    r"(?:\s*(?:-|to)\s*(?:EP?)?\s*(?P<last>\d{1,4}))?(?:\s*\))?)?"
    r"(?![0-9A-Za-z])",
    re.I,
)
_EPISODE_ONLY_RE = re.compile(r"\bEP\s*\(?\s*\d", re.I)
_QUERY_SEASON_RE = re.compile(r"\bS(\d{1,2})(?:\s*E(\d{1,4}))?\b", re.I)


@dataclass(frozen=True, slots=True)
class Magnet:
    """A magnet link as found on a topic page."""

    infohash: str
    uri: str
    size: int
    name: str


@dataclass(frozen=True, slots=True)
class Episodes:
    """Season and episode numbers read from a release title."""

    season: int
    first: int | None = None  # None means a whole-season pack
    last: int | None = None


@dataclass(frozen=True, slots=True)
class Release:
    """One search result, ready to be written to the feed."""

    infohash: str
    magnet: str
    title: str
    size: int
    date: int
    views: int
    details: str
    categories: tuple[int, ...]
    episodes: Episodes | None


def parse_magnets(page: str) -> list[Magnet]:
    """Return every unique magnet link on a topic page, in page order."""
    found: dict[str, Magnet] = {}
    for raw in _MAGNET_RE.findall(page):
        uri = html.unescape(raw)
        params = parse_qs(urlsplit(uri).query)
        infohash = params.get("xt", [""])[0].rsplit(":", 1)[-1].lower()
        if not _HASH_RE.fullmatch(infohash) or infohash in found:
            continue
        name = params.get("dn", [""])[0]
        try:
            size = int(params.get("xl", ["0"])[0])
        except ValueError:
            size = 0
        found[infohash] = Magnet(infohash, uri, size if size > 0 else size_from_name(name), name)
    return list(found.values())


def size_from_name(name: str) -> int:
    """Fallback for magnets without `xl=`: read a size such as "1.4GB" from the name."""
    match = _SIZE_RE.search(name)
    return int(float(match[1]) * _UNITS[match[2].upper()]) if match else 0


def _format_episodes(episodes: Episodes) -> str:
    text = f"S{episodes.season:02d}"
    if episodes.first is not None:
        text += f"E{episodes.first:02d}"
        if episodes.last is not None:
            text += f"-E{episodes.last:02d}"
    return text


def normalise_title(name: str, fallback: str) -> tuple[str, Episodes | None]:
    """Turn a magnet file name into a title that Radarr and Sonarr can parse."""
    title = _NAME_EXT_RE.sub("", _NAME_PREFIX_RE.sub("", name)).strip() or fallback.strip()
    # Radarr and Sonarr recognise 2160p, not "4K".
    if "2160p" not in title.lower():
        title = re.sub(r"\b4K\b", "2160p", title, flags=re.I)

    match = _SEASON_RE.search(title)
    if not match:
        return title, None
    episodes = Episodes(
        season=int(match["season"]),
        first=int(match["first"]) if match["first"] else None,
        last=int(match["last"]) if match["last"] else None,
    )
    title = title[: match.start()] + _format_episodes(episodes) + title[match.end() :]
    return title, episodes


def categories_for(title: str, episodes: Episodes | None) -> tuple[int, int]:
    """Return (sub-category, parent category), most specific first."""
    is_tv = episodes is not None or bool(_EPISODE_ONLY_RE.search(title))
    low = title.lower()
    if "2160p" in low:
        return (TV_UHD, TV) if is_tv else (MOVIES_UHD, MOVIES)
    if "1080p" in low or "720p" in low:
        return (TV_HD, TV) if is_tv else (MOVIES_HD, MOVIES)
    return (TV_SD, TV) if is_tv else (MOVIES_SD, MOVIES)


def split_query(
    query: str, season: str = "", episode: str = ""
) -> tuple[str, int | None, int | None]:
    """Separate search words from season/episode numbers.

    Sonarr sends `season`/`ep` parameters; manual searches put
    "S01E05" inside the query. The site search only understands the words.
    """
    number = int(season) if season.isdecimal() else None
    ep = int(episode) if episode.isdecimal() else None  # daily shows send "12/24"
    if match := _QUERY_SEASON_RE.search(query):
        number = int(match[1]) if number is None else number
        ep = int(match[2]) if ep is None and match[2] else ep
        query = query[: match.start()] + query[match.end() :]
    return " ".join(query.split()), number, ep


def matches_episode(release: Release, season: int | None, episode: int | None) -> bool:
    """Whether a release satisfies the requested season and episode."""
    if season is None:
        return True
    found = release.episodes
    if found is None or found.season != season:
        return False
    if episode is None or found.first is None:
        return True
    return found.first <= episode <= (found.last or found.first)

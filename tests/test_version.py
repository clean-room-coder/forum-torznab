import tomllib
from pathlib import Path

import forum_torznab


def test_version_matches_pyproject():
    path = Path(__file__).parents[1] / "pyproject.toml"
    project = tomllib.loads(path.read_text(encoding="utf-8"))["project"]
    assert forum_torznab.__version__ == project["version"]

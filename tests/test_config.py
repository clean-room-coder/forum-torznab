import pytest
from pydantic import ValidationError

from forum_torznab.config import Settings


def test_site_url_is_required(monkeypatch):
    monkeypatch.delenv("SITE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_env_file_and_empty_values(tmp_path, monkeypatch):
    monkeypatch.delenv("SITE_URL", raising=False)
    monkeypatch.delenv("API_KEY", raising=False)
    env_file = tmp_path / "settings.env"
    env_file.write_text("SITE_URL=https://new.invalid\nAPI_KEY=\nUNRELATED_SETTING=1\n")
    settings = Settings(_env_file=env_file)
    assert settings.site_url == "https://new.invalid/"
    assert settings.api_key is None


@pytest.mark.parametrize("url", ["example.org", "file:///etc/passwd", "https://"])
def test_rejects_bad_url(url):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, site_url=url)

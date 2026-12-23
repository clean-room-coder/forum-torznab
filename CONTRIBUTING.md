# Contributing

Thanks for helping. Bug reports, site-layout fixes and small focused features are all welcome.

## How to contribute

Nobody pushes to `main` directly; every change arrives as a pull request.

1. **Fork** the repository. (Maintainers with write access can branch in this repository instead.)
2. Create a branch from `main` with one of the prefixes below. This applies in forks too.
3. Commit, push, and open a pull request against `main`.
4. CI must pass, review comments must be resolved and the project owner must approve. The pull
   request is then squash-merged.

| Prefix      | For                               | Example                    |
| ----------- | --------------------------------- | -------------------------- |
| `feature/`  | New behaviour                     | `feature/category-filter`  |
| `bugfix/`   | Fixing a bug                      | `bugfix/episode-parsing`   |
| `hotfix/`   | Urgent fix to a released version  | `hotfix/search-timeout`    |
| `docs/`     | Documentation only                | `docs/vpn-steps`           |
| `refactor/` | Restructuring without new behaviour | `refactor/site-client`   |
| `test/`     | Tests only                        | `test/size-parsing`        |
| `ci/`       | Workflows                         | `ci/cache-uv`              |
| `chore/`    | Dependencies and housekeeping     | `chore/update-ruff`        |

For anything large, open an issue first.

## Setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.14 (uv installs it if missing).

```bash
git clone <your fork>
cd forum-torznab
git switch -c feature/my-change
uv sync
uv run pre-commit install
```

The hooks run on every commit: [gitleaks](https://github.com/gitleaks/gitleaks) blocks secrets, then
ruff lints and formats. If ruff changes a file, stage it and commit again. The first run takes a few
minutes while gitleaks is built.

To run your changes in a container, use the development compose file:

```bash
cp .env.example .env    # set SITE_URL
docker compose -f docker-compose.yaml -f docker-compose.dev.yaml up -d --build
```

## Before opening a pull request

CI runs the last four; please run them all first. Secret scanning happens only in the hook.

```bash
uv run pre-commit run --all-files
uv run ruff check
uv run ruff format --check
uv run pytest
docker compose -f docker-compose.yaml -f docker-compose.dev.yaml build
```

## Guidelines

- Public code needs Google-style docstrings (ruff's pydocstyle rules).
- Keep it lightweight. Discuss a new runtime dependency in an issue first.
- All I/O is `async`. Do not call blocking functions from a request handler.
- Tests must not contact the real site. Add a fake response in `tests/conftest.py`.
- A change in the site's layout should come with a test that reproduces it.
- New settings go in `config.py`, `.env.example`, `docker-compose.yaml` and `docs/configuration.md`.
- Update `uv.lock` with `uv lock` when you change dependencies, and commit it.

## Where things live

| File                              | What to change there                        |
| --------------------------------- | ------------------------------------------- |
| `src/forum_torznab/config.py`     | Settings and defaults                       |
| `src/forum_torznab/site.py`       | How the site is searched and fetched        |
| `src/forum_torznab/releases.py`   | Title clean-up, sizes, episodes, categories |
| `src/forum_torznab/torznab.py`    | XML output and capabilities                 |
| `src/forum_torznab/app.py`        | HTTP routes                                 |
| `docs/`                           | Guides linked from the README               |

Dependencies are managed with uv: `uv add <package>`, `uv add --dev <package>` and
`uv lock --upgrade`.

Maintainers: see [publishing a release](docs/publishing.md).

## Never include

- Your `.env`, API keys, VPN keys or other credentials
- Logs or screenshots that show your IP address or host names
- Magnet links or files of copyrighted works

By contributing you agree that your work is released under the [MIT license](LICENSE).

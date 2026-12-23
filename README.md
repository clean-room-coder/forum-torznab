<p align="center">
  <img src="docs/assets/banner.svg" alt="forum-torznab: one topic in, every release out" width="880">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="#build-from-source">Build from source</a> &nbsp;·&nbsp;
  <a href="docs/prowlarr.md">Prowlarr</a> &nbsp;·&nbsp;
  <a href="docs/configuration.md">Configuration</a> &nbsp;·&nbsp;
  <a href="docs/performance.md">Performance</a> &nbsp;·&nbsp;
  <a href="docs/troubleshooting.md">Troubleshooting</a>
</p>

Forum-style torrent sites often pack several releases into one topic: 4K, 1080p, 720p and small
rips. **forum-torznab** splits them up, so Radarr and Sonarr see each one separately, with its real
size, and can pick the quality you actually want.

<p align="center">
  <img src="docs/assets/demo.svg" alt="Terminal demo: start the container, check health, list releases" width="880">
</p>

## Why use it

<table>
  <tr>
    <td width="44"><img src="docs/assets/icons/split.svg" width="28" alt=""></td>
    <td><b>One result per release</b><br>Every magnet in a topic, not just one per topic.</td>
    <td width="44"><img src="docs/assets/icons/speed.svg" width="28" alt=""></td>
    <td><b>Quick</b><br>Around a second for a new search, instant when cached.</td>
  </tr>
  <tr>
    <td><img src="docs/assets/icons/tv.svg" width="28" alt=""></td>
    <td><b>Movies and TV</b><br>Season and episode search that Sonarr understands.</td>
    <td><img src="docs/assets/icons/feather.svg" width="28" alt=""></td>
    <td><b>Lightweight</b><br>One FastAPI process, no database, a small Alpine image.</td>
  </tr>
  <tr>
    <td><img src="docs/assets/icons/sliders.svg" width="28" alt=""></td>
    <td><b>Your settings</b><br>Site address and tuning live in <code>.env</code>.</td>
    <td><img src="docs/assets/icons/shield.svg" width="28" alt=""></td>
    <td><b>Locked down</b><br>Non-root, read-only container with optional API key.</td>
  </tr>
</table>

## When to use it

**A good fit** if you run Prowlarr with Radarr or Sonarr, and a site you're allowed to use has no
indexer of its own and lists several magnets per topic.

**Not the right tool** if Prowlarr already supports your site, if you need seeder counts or
IMDb/TMDB ID search, or if the site sits behind a Cloudflare challenge.

No site is built in. It expects a JSON search API at `search/api/search.php` and magnet links on
forum topic pages.

## Quick start

You need Docker with Compose.

**1. Get it running**

No clone or build needed. Fetch two files and start the published image:

```bash
mkdir forum-torznab && cd forum-torznab
curl -fsSLO https://github.com/clean-room-coder/forum-torznab/releases/latest/download/docker-compose.yaml
curl -fsSL -o .env https://github.com/clean-room-coder/forum-torznab/releases/latest/download/env.example
```

Set `SITE_URL` in `.env` (and `API_KEY` if you like), then:

```bash
docker compose up -d
```

The image is `ghcr.io/clean-room-coder/forum-torznab`, built for `amd64` and `arm64`. To update:
`docker compose pull && docker compose up -d`.

**2. Add it to Prowlarr**

**Indexers → Add Indexer → Generic Torznab**, then:

| Field    | Value                               |
| -------- | ----------------------------------- |
| URL      | `http://localhost:8099/`            |
| API Path | `/api`                              |
| API Key  | your `API_KEY`, or leave it empty   |

Press **Test**, then **Save**. That's it.

> Prowlarr running in Docker? `localhost` won't reach it. See [Connecting Prowlarr](docs/prowlarr.md).

## Optional: add a VPN

A good idea, though not required to run. The app has no proxy setting, so set the VPN up around it:
on your host, on your router, or with a VPN container you already use.

Prowlarr's indexer proxy tags won't do this job. [Here's why](docs/vpn.md).

## Build from source

For changing the code, or if you'd rather not run a prebuilt image:

```bash
git clone https://github.com/clean-room-coder/forum-torznab.git
cd forum-torznab
cp .env.example .env          # set SITE_URL
docker compose -f docker-compose.yaml -f docker-compose.dev.yaml up -d --build
```

[`docker-compose.dev.yaml`](docker-compose.dev.yaml) only adds the build step on top of
[`docker-compose.yaml`](docker-compose.yaml).

## How it works

<p align="center">
  <img src="docs/assets/flow.svg" alt="Radarr or Sonarr, Prowlarr, forum-torznab, a VPN, then your site" width="880">
</p>

You search in Radarr or Sonarr, Prowlarr asks this service, and it reads the matching topics
[all at once](docs/performance.md) and hands back one result per magnet.

## What's in the box

| File                                                 | What it does                                    |
| ---------------------------------------------------- | ----------------------------------------------- |
| [`docker-compose.yaml`](docker-compose.yaml)         | Runs the published image on `127.0.0.1:8099`    |
| [`docker-compose.dev.yaml`](docker-compose.dev.yaml) | Builds from source instead                      |
| [`Dockerfile`](Dockerfile)                           | Builds the image and starts the server          |
| [`.env.example`](.env.example)                       | Every setting, ready to copy                    |

## Read more

- [Connecting Prowlarr](docs/prowlarr.md)
- [Configuration](docs/configuration.md)
- [VPN suggestions](docs/vpn.md)
- [Performance](docs/performance.md)
- [API reference](docs/api.md)
- [Troubleshooting and limits](docs/troubleshooting.md)
- [Publishing a release](docs/publishing.md)
- [Contributing](CONTRIBUTING.md) and [security](SECURITY.md)

## A note on use

This project hosts no content and isn't affiliated with any site. Downloading or sharing
copyrighted material without permission is illegal in most countries; how you use it is up to you.

[MIT licensed](LICENSE).

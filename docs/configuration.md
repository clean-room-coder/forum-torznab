# Configuration

[Back to the README](../README.md)

Put settings in `.env` next to [`docker-compose.yaml`](../docker-compose.yaml), starting from
[`.env.example`](../.env.example). After a change, run `docker compose up -d`.

## App

| Variable           | Default          | What it does                                     |
| ------------------ | ---------------- | ------------------------------------------------ |
| `SITE_URL`         | **required**     | Base address of the site                         |
| `API_KEY`          | none             | If set, `/api` requires `apikey=`                |
| `MAX_TOPICS`       | `15`             | Topics opened per search (1–100)                 |
| `CONCURRENCY`      | `8`              | Parallel requests to the site (1–16)             |
| `SEARCH_TIMEOUT`   | `20`             | Seconds to wait for topics before answering      |
| `REQUEST_TIMEOUT`  | `30`             | Seconds per request to the site                  |
| `CACHE_TTL`        | `1800`           | Seconds a topic page is cached                   |
| `SEARCH_CACHE_TTL` | `300`            | Seconds a search is cached (`0` turns it off)    |
| `SEEDERS`          | `1`              | Seeder count to report (the site gives none)     |
| `USER_AGENT`       | a Firefox string | Sent to the site                                 |
| `LOG_LEVEL`        | `INFO`           | `DEBUG`, `INFO`, `WARNING` or `ERROR`            |

## Docker Compose

| Variable          | Default     | What it does                          |
| ----------------- | ----------- | ------------------------------------- |
| `PUBLISH_ADDRESS` | `127.0.0.1` | Host address the port is published on |
| `PUBLISH_PORT`    | `8099`      | Host port                             |
| `IMAGE_TAG`       | `latest`    | Image version to run, such as `1.0.0` |

Inside the container the server always listens on `8099`, as set in the
[`Dockerfile`](../Dockerfile).

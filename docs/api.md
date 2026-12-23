# API reference

[Back to the README](../README.md)

| Endpoint      | Purpose                                                                  |
| ------------- | ------------------------------------------------------------------------ |
| `GET /health` | Returns `ok`                                                             |
| `GET /api`    | [Torznab](https://torznab.github.io/spec-1.3-draft/torznab/Specification-v1.3.html) |

## `/api` parameters

| Parameter         | Meaning                                                   |
| ----------------- | --------------------------------------------------------- |
| `t`               | `caps`, `search` (default), `movie` or `tvsearch`         |
| `q`               | Search words. Empty lists recent releases                 |
| `season`, `ep`    | Filter TV results. `S01E02` inside `q` works too          |
| `cat`             | Comma-separated category IDs                              |
| `offset`, `limit` | Paging, up to 100 per page                                |
| `apikey`          | Needed when `API_KEY` is set                              |

Categories: Movies `2000` (SD `2030`, HD `2040`, UHD `2045`) and TV `5000` (SD `5030`, HD `5040`,
UHD `5045`).

```bash
curl "http://localhost:8099/api?t=search&q=example&apikey=$API_KEY"
```

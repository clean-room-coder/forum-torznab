# Connecting Prowlarr

[Back to the README](../README.md)

## Pick the address

| Prowlarr runs…                  | URL to enter                                                     |
| ------------------------------- | ---------------------------------------------------------------- |
| on the same host, not in Docker | `http://localhost:8099/`                                         |
| in the same compose project     | `http://forum-torznab:8099/`                                     |
| in another compose project      | `http://forum-torznab:8099/`, after sharing a network (below)    |
| on another machine              | `http://<this-host>:8099/`, after publishing the port (below)    |

## Add the indexer

1. **Indexers → Add Indexer → Generic Torznab**
2. **URL:** from the table. **API Path:** `/api`
3. **API Key:** your `API_KEY`, or empty if you didn't set one
4. **Test**, then **Save**

Prowlarr reads the search modes and categories by itself.

## Share a Docker network

If Prowlarr lives in its own compose project, add this to **its** compose file:

```yaml
services:
  prowlarr:
    networks: [default, torznab]

networks:
  torznab:
    external: true
    name: forum-torznab_default
```

The network name comes from the `name:` line in [`docker-compose.yaml`](../docker-compose.yaml).

## Reach it from another machine

In `.env`, set `PUBLISH_ADDRESS` to this host's LAN IP and set an `API_KEY`. Keep it off the
public internet.

# Performance

[Back to the README](../README.md)

## What to expect

| Search                        | Before tuning | Now          |
| ----------------------------- | ------------- | ------------ |
| New search                    | 2.5 – 5.0 s   | 0.75 – 1.2 s |
| First search after a restart  | 3.7 – 4.3 s   | 1.7 – 2.3 s  |
| Repeated search (cached)      | under 20 ms   | under 20 ms  |

Measured on one home connection through a VPN, opening 15 topics per search. Your numbers depend
on the site, your line and your VPN server.

Prowlarr adds its own pacing: in testing it sent back-to-back requests 2 seconds apart.

## Where the speed comes from

- Topic pages are requested at their final address, skipping the site's redirect.
- Pages are fetched 8 at a time over reused connections.
- Identical searches arriving together make one trip to the site.
- Topic pages and search results are cached.
- A slow topic is left out after `SEARCH_TIMEOUT` and keeps loading for next time.

## Tuning

- Want it faster? Lower `MAX_TOPICS`. Fewer topics means fewer pages to read.
- Site refusing requests? Lower `CONCURRENCY`.

See [Configuration](configuration.md).

# VPN suggestions

[Back to the README](../README.md)

Using a VPN is optional, and recommended. The app has no proxy or VPN setting, and ignores
`HTTP_PROXY` and `HTTPS_PROXY`, so set it up around the app:

- **On the host.** Simplest if the whole machine can use the VPN.
- **On your router.** Covers every device behind it.
- **A VPN container you already run.** Give this service that container's network with Compose's
  `network_mode`, and remove its `ports` entry (publish the port on the VPN container instead).

## Why Prowlarr tags aren't enough

Prowlarr's *Indexer Proxy* tags only affect the connection from Prowlarr to this service. The
requests to the site are made by this service, so they need their own route.

## Check it

Ask the container which public IP it has. It should be your VPN's, not your own.

```bash
docker compose exec forum-torznab python -c \
  "import urllib.request as u; print(u.urlopen('https://ifconfig.me/ip').read().decode())"
```

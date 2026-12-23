# Troubleshooting and limits

[Back to the README](../README.md)

Start with the logs: `docker compose logs -f forum-torznab`

| You see                             | Try this                                                  |
| ----------------------------------- | --------------------------------------------------------- |
| `set SITE_URL in .env`              | Add `SITE_URL=` with the site's address to `.env`         |
| `denied` or `unauthorized` on pull  | The package is private; see [Publishing](publishing.md)   |
| `manifest unknown` on pull          | No image with that `IMAGE_TAG`; check the releases page   |
| `upstream error: ConnectError`      | Check `SITE_URL`; the domain may have moved, or VPN is down |
| `upstream error: HTTP 403`          | The site refuses this IP. Try another VPN location        |
| `search API did not return results` | A challenge page, or the site changed its search API      |
| Searches work but return nothing    | The topic page layout may have changed                    |
| Prowlarr test fails with 401        | The API keys don't match                                  |
| Sonarr ignores a release            | Its title has no season number it recognises              |

## Limits

- The site publishes no seeder or peer counts, so `SEEDERS` is a placeholder.
- No IMDb or TMDB ID search; matching is by title.
- Cloudflare challenges aren't solved.
- Season detection depends on how uploaders name files.

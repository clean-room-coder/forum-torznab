# Publishing a release

[Back to the README](../README.md)

For maintainers. Images go to the GitHub Container Registry (GHCR) at
`ghcr.io/clean-room-coder/forum-torznab`. The [release workflow](../.github/workflows/release.yml)
does the work and signs in with GitHub's built-in token, so there are no secrets to set up.

## First release

1. Commit, push to `main`, and wait for CI to pass.
2. Tag the version from [`pyproject.toml`](../pyproject.toml) and push the tag:

   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

3. Watch **Actions → Release**. It runs the tests, pushes the image for `amd64` and `arm64`, then
   creates a GitHub release with `docker-compose.yaml` and `env.example` attached.
4. New packages start out private. To let others pull without signing in, open the package from
   your GitHub profile's **Packages** tab, then **Package settings → Change visibility → Public**.
   A public package can't be made private again.
5. Check it from a signed-out machine:

   ```bash
   docker logout ghcr.io
   docker pull ghcr.io/clean-room-coder/forum-torznab:1.0.0
   ```

The download links in the README also need the repository itself to be public.

## Later releases

1. Set the new version in `pyproject.toml` and `src/forum_torznab/__init__.py`, then run `uv lock`.
2. Merge that change through a pull request, then tag `main` and push `vX.Y.Z` as above.

The [repository rules](../.github/rulesets/README.md) let only admins create tags, and no one can
move or delete one, so check the version before pushing.

A release tagged `v1.2.3` publishes `1.2.3`, `1.2` and `latest`.

## Push by hand

Use this only if you can't use Actions. It builds for your machine's architecture alone.

1. Create a GitHub **personal access token (classic)** with the `write:packages` scope.
2. Sign in, and paste the token at the password prompt so it stays out of your shell history:

   ```bash
   docker login ghcr.io -u <github-username>
   ```

3. Build and push:

   ```bash
   docker build -t ghcr.io/clean-room-coder/forum-torznab:1.0.0 .
   docker push ghcr.io/clean-room-coder/forum-torznab:1.0.0
   ```

## Docker Hub instead

GHCR is the default here because it sits next to the code and needs no extra account or secret.
To publish on Docker Hub as well:

1. Create a repository named `forum-torznab` on Docker Hub.
2. Create an access token with **Read & Write** permission in your account settings.
3. Sign in (paste the token at the prompt), build and push:

   ```bash
   docker login -u <dockerhub-username>
   docker build -t <dockerhub-username>/forum-torznab:1.0.0 .
   docker push <dockerhub-username>/forum-torznab:1.0.0
   ```

To make it the default, change the `image:` line in
[`docker-compose.yaml`](../docker-compose.yaml).

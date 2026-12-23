# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.14-python3.14-alpine AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
# Dependencies first, so code changes do not reinstall them
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY README.md LICENSE ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.15-alpine
# The source label links the published package to the repository
LABEL org.opencontainers.image.source="https://github.com/clean-room-coder/forum-torznab" \
    org.opencontainers.image.description="Torznab adapter for forum-style sites" \
    org.opencontainers.image.licenses="MIT"
RUN adduser -D -H -u 10001 app
COPY --from=builder /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /app
USER app
EXPOSE 8099
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8099/health', timeout=3)"]
# --no-access-log: access logs would record the apikey query parameter
CMD ["uvicorn", "forum_torznab.app:app", \
    "--host", "0.0.0.0", "--port", "8099", "--no-access-log"]

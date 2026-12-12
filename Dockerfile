# syntax=docker/dockerfile:1

# ---- Build stage: uv + git already present ----
FROM ghcr.io/astral-sh/uv:python3.15-trixie AS build

# Copy the application into the container.
COPY . /app

# Install the application dependencies (runtime only, precompiled bytecode).
WORKDIR /app
RUN uv sync --locked --no-cache --no-dev --compile-bytecode

# ---- Run stage: slim python + venv only ----
FROM python:3.15-slim

WORKDIR /app
COPY --from=build /app /app

# (Internal) application port used by the CMD and HEALTHCHECK below
ENV APP_PORT=80

# Call the venv's uvicorn directly; uv has done its job once the venv exists.
CMD exec /app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port ${APP_PORT} --log-config log-config.json

HEALTHCHECK --interval=5m --start-period=1m CMD ["python", "/app/scripts/healthcheck.py"]

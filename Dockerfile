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

# Application port used by start script and healthcheck below
ENV APP_PORT=443

CMD exec /app/scripts/start.sh

HEALTHCHECK --interval=3m CMD ["python", "/app/scripts/healthcheck.py"]

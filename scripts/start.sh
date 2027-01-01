#!/bin/sh
# Runs uvicorn with 2 workers; TLS is enabled by appending both --ssl-certfile and --ssl-keyfile
# Workers are gracefully restarted with SIGHUP to the master process (no dropped requests), e.g.
# to re-read rotated certificates. The APP_PORT itself can only change with a container restart.
set -e

# Optionally load configuration from a fixed env file (KEY=value lines; overrides `-e` variables)
if [ -f /run/secrets/home-butler.env ]; then
  set -a
  # shellcheck source=/dev/null # env file only exists at runtime in the container
  . /run/secrets/home-butler.env
  set +a
fi

CERT_ARGS=""
if [ -n "${SSL_CERTFILE}" ] && [ -n "${SSL_KEYFILE}" ]; then
  CERT_ARGS="--ssl-certfile ${SSL_CERTFILE} --ssl-keyfile ${SSL_KEYFILE}"
fi

exec /app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "${APP_PORT:-443}" --workers 2 ${CERT_ARGS} --timeout-graceful-shutdown 5 --log-config log-config.json

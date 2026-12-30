#!/bin/sh
# Runs uvicorn directly; TLS is enabled by appending --ssl-certfile/--ssl-keyfile when both
# certificate and key file are configured. Certificate/port changes otherwise need a container restart.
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

exec /app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "${APP_PORT:-443}" ${CERT_ARGS} --log-config log-config.json

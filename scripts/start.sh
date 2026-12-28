#!/bin/sh
# Runs uvicorn directly; TLS is enabled by appending --ssl-certfile/--ssl-keyfile when both
# certificate and key file are configured. Certificate/port changes otherwise need a container restart.
set -e

CERT_ARGS=""
if [ -n "${SSL_CERTFILE}" ] && [ -n "${SSL_KEYFILE}" ]; then
  CERT_ARGS="--ssl-certfile ${SSL_CERTFILE} --ssl-keyfile ${SSL_KEYFILE}"
fi

exec /app/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "${APP_PORT:-443}" ${CERT_ARGS} --log-config log-config.json

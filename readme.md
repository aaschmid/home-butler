# Settings

Can be either set via environment variable or `.env` file.

[PyViCare](https://github.com/somm15/PyViCare#prerequisites) requires these variables:

* `CLIENT_ID`
* `EMAIL`
* `PASSWORD`

To reach and check status of Apple TV:
* `APPLETV_HOST`
* `APPLETV_COMPANION_IDENTIFIER`
* `APPLETV_COMPANION_CREDENTIALS`

To run with TLS (optional, both required together) or change application port, set
the following as environment variables, read by `start.sh`.
* `APP_PORT` - application listen port (defaults to `443`)
* `SSL_CERTFILE` - path to the TLS certificate file (inside the container)
* `SSL_KEYFILE` - path to the TLS private key file (inside the container)

In a container they may be passed explicitly (e.g. `docker run -e ...`). Alternatively,
`start.sh` sources an env file (`KEY=value` lines), whose values take precedence over
`-e` variables. By default it is expected at `/run/secrets/home-butler.env`, or skip the
file entirely by injecting variables with `docker run --env-file ...` (which takes values
literally, unlike the shell-sourced file below).

Note: `/run/secrets/home-butler.env` is shell-sourced and therefore follows its
quotation, escaping and comment rules. Container env files behave different, see
[docs](https://docs.docker.com/reference/compose-file/container-spec/#env_file-format).

## Container Example

```sh
docker run \
  -v /shared/certs:/run/secrets/certs:ro \
  -v ./home-butler.env:/run/secrets/home-butler.env:ro \
  ghcr.io/aaschmid/home-butler
```

with the cert paths inside the env file:

```
SSL_CERTFILE=/run/secrets/certs/cert.pem
SSL_KEYFILE=/run/secrets/certs/key.pem

CLIENT_ID=X
EMAIL=Y
...
APPLETV_COMPANION_CREDENTIALS=Z
```

# Pairing AppleTV

This is currently done manually with the following steps:

* Remove current config: `rm ~/.pyatv.conf`
* Start Pairing with `uv run atvremote wizard --protocol companion --remote-name "atvremote" --verbose`
* Look up identifier and credentials in `~/.pyatv.conf`

# AppleTV status endpoint

`GET /appletv` returns the current AppleTV system status:

```json
{
  "active": 1,
  "atv": {"host": "192.168.1.100", "port": 49153, "status": "connected"},
  "idle": 0,
  "state": "awake",
  "screensaver": 0
}
```

`state` is one of `awake`, `screensaver`, `idle`, `asleep`, `unknown`. `active` is `1` unless
the state is `asleep` or `unknown`. `idle` and `screensaver` are `1` when the state matches.
The connection is re-established transparently on connection loss; if the device is
unreachable the endpoint responds with `503`.

# Troubleshooting

The container exits with status `143` on `docker stop`. This is expected: `143 = 128 + SIGTERM`,
and uvicorn re-raises the SIGTERM it caught after completing its graceful shutdown, so the exit
code reflects the stop signal — not a crash. No action needed.

On RouterOS the container may instead exit with `signal 9` when stopped: RouterOS sends the
stop signal, waits its `stop-time` (default 10s) and then kills the container. Shutdown is
therefore bounded hard: uvicorn's `--timeout-graceful-shutdown 5` caps in-flight requests and
`AppleTvClient.close()` gives the AppleTV teardown at most 3s. If stops still get killed, raise
the container's `stop-time` above ~8s.

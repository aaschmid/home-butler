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

To run with TLS (optional, both required together), set the following as environment
variables,  not in the `.env` file, since they are consumed by the start script and uvicorn, not by the application:
* `SSL_CERTFILE` - path to the TLS certificate file (inside the container)
* `SSL_KEYFILE` - path to the TLS private key file (inside the container)

Applications `start.sh` defaults to port `443`. It is overridable via `APP_PORT`.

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

"""Container healthcheck: healthy only when the API responds and reports status_code 1 (no persistent errors)."""

import json
import os
import ssl
import sys
import urllib.request

port = os.environ.get("APP_PORT", "443")

scheme = "https" if os.environ.get("SSL_CERTFILE") and os.environ.get("SSL_KEYFILE") else "http"
# Certificates are often self-signed/internally issued; skip verification for the local health endpoint
context = ssl._create_unverified_context() if scheme == "https" else None

try:
    with urllib.request.urlopen(f"{scheme}://127.0.0.1:{port}/health", timeout=5, context=context) as response:
        body = json.load(response)
        status_code = body["status_code"]
        status_message = body["status_message"]
        if status_code == 1:
            print(f"healthy ({status_message})")
            sys.exit(0)
        print(f"unhealthy ({status_message}; status_code={status_code})", file=sys.stderr)
        sys.exit(1)
except Exception as e:  # noqa: BLE001 -- catch all because any failure (network, JSON, missing key) means unhealthy
    print(f"healthcheck failed (error: {e})", file=sys.stderr)
    sys.exit(1)

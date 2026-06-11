"""Fetches the Chrome DevTools WebSocket debugger URL.

Playwright's ``connect_over_cdp`` accepts either the HTTP endpoint
(``http://localhost:9222``) or the browser-level WebSocket URL. This helper
queries the DevTools JSON API and returns the WebSocket URL so the connection
can be made explicit and validated before driving the browser.
"""

from __future__ import annotations

import time

import requests


def get_ws_url(debug_port: int = 9222, host: str = "127.0.0.1", timeout: float = 30.0) -> str:
    """Return the browser-level ``webSocketDebuggerUrl`` for the running Chrome.

    Retries until the endpoint responds or ``timeout`` seconds elapse.
    """
    url = f"http://{host}:{debug_port}/json/version"
    deadline = time.time() + timeout
    last_error: Exception | None = None

    while time.time() < deadline:
        try:
            response = requests.get(url, timeout=2)
            response.raise_for_status()
            data = response.json()
            ws_url = data.get("webSocketDebuggerUrl")
            if ws_url:
                return ws_url
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
        time.sleep(0.5)

    raise RuntimeError(
        f"Could not obtain the Chrome WebSocket URL from {url}. "
        f"Last error: {last_error}"
    )


def get_http_endpoint(debug_port: int = 9222, host: str = "127.0.0.1") -> str:
    """Return the CDP HTTP endpoint that Playwright can also connect to."""
    return f"http://{host}:{debug_port}"


if __name__ == "__main__":
    from config import get_config

    cfg = get_config()
    print(get_ws_url(cfg.chrome_debug_port))

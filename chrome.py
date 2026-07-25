"""Starts a real Chrome instance in remote debugging mode.

The bot drives an actual Chrome browser (rather than a bundled Chromium) so the
manual Cloudflare + OTP verification can be completed by the user in a familiar,
persistent profile. Playwright then attaches to it over the CDP endpoint.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

# Common Chrome/Chromium executable names/paths per platform.
_CANDIDATES = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_chrome(explicit_path: str = "") -> str:
    """Locate a Chrome/Chromium executable, preferring an explicit path."""
    if explicit_path:
        if Path(explicit_path).exists() or shutil.which(explicit_path):
            return explicit_path
        raise FileNotFoundError(f"CHROME_PATH does not exist: {explicit_path}")

    for candidate in _CANDIDATES:
        resolved = shutil.which(candidate) if os.path.basename(candidate) == candidate else candidate
        if resolved and Path(resolved).exists():
            return resolved
        if resolved and shutil.which(resolved):
            return resolved
    raise FileNotFoundError(
        "Could not find a Chrome/Chromium executable. Set CHROME_PATH in your .env."
    )


def _port_is_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def launch_chrome(
    user_data_dir: str,
    debug_port: int = 9222,
    chrome_path: str = "",
    extra_args: list[str] | None = None,
) -> subprocess.Popen | None:
    """Launch Chrome with remote debugging enabled.

    If a Chrome instance is already listening on ``debug_port`` it is reused and
    ``None`` is returned. Otherwise a new process is started and returned so the
    caller can manage its lifetime.
    """
    if _port_is_open(debug_port):
        print(f"[chrome] Reusing existing Chrome on port {debug_port}.")
        return None

    executable = find_chrome(chrome_path)
    data_dir = Path(user_data_dir).expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    args = [
        executable,
        f"--remote-debugging-port={debug_port}",
        f"--user-data-dir={data_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--start-maximized",
    ]

    # Auto-fallback to headless if running on Linux and DISPLAY is missing
    if sys.platform.startswith("linux") and "DISPLAY" not in os.environ:
        print("[chrome] DISPLAY is missing. Launching Chrome in headless mode with --no-sandbox...")
        args.extend(["--headless", "--no-sandbox"])

    if extra_args:
        args.extend(extra_args)

    print(f"[chrome] Launching: {executable} (debug port {debug_port})")

    # We will log to chrome_launch.log for better debugging
    log_file_path = Path("chrome_launch.log")
    log_file = open(log_file_path, "w", encoding="utf-8")

    process = subprocess.Popen(
        args,
        stdout=log_file,
        stderr=log_file,
    )
    # Close parent-side file handle immediately to prevent file descriptor leaks.
    # The child process still has its duplicated handles for output redirection.
    log_file.close()

    deadline = time.time() + 30
    while time.time() < deadline:
        if _port_is_open(debug_port):
            print("[chrome] Remote debugging endpoint is ready.")
            return process
        if process.poll() is not None:
            # Read and print the last 20 lines of chrome_launch.log to help diagnose
            try:
                logs = log_file_path.read_text(encoding="utf-8").splitlines()
                last_logs = "\n".join(logs[-20:])
                print(f"[chrome] Chrome process terminated early. Last logs:\n{last_logs}")
            except Exception as e:
                print(f"[chrome] Failed to read logs: {e}")
            raise RuntimeError("Chrome exited before the debug port became available.")
        time.sleep(0.5)

    raise TimeoutError(
        f"Chrome did not open the debug port {debug_port} within 30 seconds."
    )


if __name__ == "__main__":
    # Allow running `python chrome.py` to manually start a debug Chrome.
    from config import get_config

    cfg = get_config()
    proc = launch_chrome(cfg.chrome_user_data_dir, cfg.chrome_debug_port, cfg.chrome_path)
    if proc is None:
        print("Chrome already running with remote debugging.")
        sys.exit(0)
    print("Chrome launched. Press Ctrl+C to terminate.")
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()

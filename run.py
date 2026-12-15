"""PhotoVault desktop launcher.

    python run.py            -> native window (WebView2 via pywebview), browser as fallback
    python run.py --browser  -> open in the default browser instead
    python run.py --serve    -> server only (no window / browser), e.g. for development
"""
from __future__ import annotations

import socket
import sys
import threading
import time
import webbrowser


def _free_port(preferred: int = 8765) -> int:
    for port in (preferred, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("no free port")


def _wait(port: int, timeout: float = 15) -> None:
    t = time.time()
    while time.time() - t < timeout:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.05)


def _log_to_file() -> None:
    """A windowed .exe has no console: send output to %LOCALAPPDATA%/PhotoVault/photovault.log."""
    if sys.stdout is None or sys.stderr is None:
        from photovault.config import CACHE_DIR

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        log = open(CACHE_DIR / "photovault.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def main() -> None:
    _log_to_file()
    import uvicorn

    from photovault.api import app

    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    _wait(port)
    url = f"http://127.0.0.1:{port}"

    if "--browser" not in sys.argv and "--serve" not in sys.argv:
        try:
            import webview

            webview.create_window("PhotoVault", url, width=1360, height=880, min_size=(1000, 680),
                                  background_color="#0d0f14")
            webview.start()
            server.should_exit = True
            return
        except Exception as e:  # pywebview / WebView2 unavailable -> browser
            print(f"Native window unavailable ({e}); opening the browser.")

    print(f"PhotoVault running at {url}  (Ctrl+C to quit)", flush=True)
    if "--serve" not in sys.argv:
        webbrowser.open(url)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.should_exit = True


if __name__ == "__main__":
    main()

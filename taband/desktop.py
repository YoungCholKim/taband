"""TaBand desktop app (Windows / macOS / Linux).

Runs the server in the background and shows the UI in a native window using
pywebview (``pip install pywebview``). Without pywebview it opens your browser.

    python desktop.py
    python desktop.py --lan      # also let your phone connect to this PC
"""

import argparse
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
os.chdir(BASE)


def free_port(preferred=8000):
    for port in (preferred, 0):
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", port))
            return s.getsockname()[1]
        except OSError:
            continue
        finally:
            s.close()
    raise RuntimeError("no free port")


def start_server(host, port):
    import uvicorn

    config = uvicorn.Config("app.server:app", host=host, port=port, log_level="warning")
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "api/health", timeout=1)
            return server, url
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def main():
    ap = argparse.ArgumentParser(description="TaBand desktop")
    ap.add_argument("--lan", action="store_true", help="also serve phones/tablets on the same Wi-Fi")
    ap.add_argument("--browser", action="store_true", help="use the web browser instead of a window")
    ap.add_argument("--max-upload-mb", type=int, default=None,
                    help="largest song file accepted (default 1024, 0 = no limit)")
    args = ap.parse_args()

    if args.max_upload_mb is not None:
        os.environ["TABAND_MAX_UPLOAD_MB"] = str(args.max_upload_mb)
    port = free_port()
    server, url = start_server("0.0.0.0" if args.lan else "127.0.0.1", port)
    if args.lan:
        from serve import lan_addresses

        for a in lan_addresses():
            print(f"Phone/tablet: http://{a}:{port}/")

    webview = None
    if not args.browser:
        try:
            import webview  # pywebview
        except ImportError:
            print("pywebview not installed - opening the browser instead (pip install pywebview)")

    if webview:
        webview.create_window("TaBand", url, width=1180, height=820, min_size=(380, 560))
        webview.start()
        server.should_exit = True
    else:
        webbrowser.open(url)
        print(f"TaBand running at {url}  (Ctrl+C to quit)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.should_exit = True


if __name__ == "__main__":
    main()

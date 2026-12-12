"""Start the TaBand web server.

    python serve.py                 # this computer only: http://127.0.0.1:8000
    python serve.py --lan           # also reachable from phones/tablets on the same Wi-Fi
    python serve.py --port 9000 --open

If port 8000 is busy (for example an older TaBand still running), the next free
port is used and the reason is printed.
"""

import argparse
import os
import socket
import sys
import threading
import urllib.request
import webbrowser


def lan_addresses():
    addrs = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("192.0.2.1", 80))  # no packets are sent; picks the outward interface
        addrs.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addrs.add(info[4][0])
    except OSError:
        pass
    return sorted(a for a in addrs if not a.startswith("127."))


def port_free(host, port):
    """True if we can listen on host:port right now."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def taband_at(port):
    """True if a TaBand server already answers on this port."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.5) as r:
            return b'"instruments"' in r.read()
    except OSError:
        return False


def explain_busy(port):
    if taband_at(port):
        print(f" Another TaBand server is already running on port {port}")
        print(" (it keeps the settings it was started with). Stop it with Ctrl+C in its")
        print(" window to free the port, or keep using it at "
              f"http://127.0.0.1:{port}/")
    else:
        print(f" Port {port} is used by another program.")
    if sys.platform == "win32":
        print(f" Find it:  netstat -ano | findstr :{port}    then  taskkill /PID <pid> /F")
    else:
        print(f" Find it:  lsof -i :{port}    then  kill <pid>")


def main(argv=None):
    ap = argparse.ArgumentParser(description="TaBand web server")
    ap.add_argument("--host", default=None, help="bind address (default 127.0.0.1, or 0.0.0.0 with --lan)")
    ap.add_argument("--port", type=int, default=None,
                    help="port to use (default 8000, or the next free one if 8000 is busy)")
    ap.add_argument("--lan", action="store_true", help="allow phones/tablets on the local network")
    ap.add_argument("--open", action="store_true", help="open the browser")
    ap.add_argument("--max-upload-mb", type=int, default=None,
                    help="largest song file accepted (default 1024, 0 = no limit)")
    args = ap.parse_args(argv)

    try:
        import uvicorn
    except ImportError:
        sys.exit("Missing packages. Run:  pip install -r requirements-web.txt")

    if args.max_upload_mb is not None:
        os.environ["TABAND_MAX_UPLOAD_MB"] = str(args.max_upload_mb)
    host = args.host or ("0.0.0.0" if args.lan else "127.0.0.1")
    port = args.port or int(os.environ.get("PORT", "8000"))
    if not port_free(host, port):
        explain_busy(port)
        if args.port or os.environ.get("PORT"):
            sys.exit(f" Port {port} was asked for explicitly, so not starting. Pick another with --port.")
        start = port
        port = next((p for p in range(start + 1, start + 50) if port_free(host, p)), None)
        if port is None:
            sys.exit(" No free port found. Use --port to choose one.")
        print(f" Starting this server on port {port} instead.\n")
    args.port = port
    url = f"http://127.0.0.1:{args.port}/"
    print("=" * 56)
    print(" TaBand is running")
    print(f"   This computer : {url}")
    if host in ("0.0.0.0", "::"):
        for a in lan_addresses():
            print(f"   Phone/tablet  : http://{a}:{args.port}/   (same Wi-Fi)")
    print(" Press Ctrl+C to stop.")
    print("=" * 56)
    if args.open:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.server:app", host=host, port=args.port, log_level="warning")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.getcwd())
    main()

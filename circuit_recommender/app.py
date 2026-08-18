"""
Launches the SolderShop web UI locally and opens it in your browser.

Run:
    python3 app.py

This starts a small local HTTP server (Python standard library only, no
pip installs needed) serving the webapp/ folder, then opens
http://localhost:8000 in your default browser automatically.

Press Ctrl+C in the terminal to stop the server.
"""
import http.server
import socketserver
import webbrowser
import os
import sys
import threading

PORT = 8000
WEBAPP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webapp")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEBAPP_DIR, **kwargs)

    def log_message(self, format, *args):
        # quieter console output
        sys.stderr.write("  [server] %s\n" % (format % args))


def find_open_port(start_port):
    port = start_port
    while port < start_port + 20:
        try:
            with socketserver.TCPServer(("", port), Handler):
                return port
        except OSError:
            port += 1
    raise RuntimeError("Could not find an open port")


def main():
    if not os.path.isdir(WEBAPP_DIR):
        print(f"ERROR: could not find the webapp folder at {WEBAPP_DIR}")
        print("Make sure app.py sits next to the webapp/ directory.")
        sys.exit(1)

    port = PORT
    with socketserver.TCPServer(("", port), Handler) as httpd:
        url = f"http://localhost:{port}"
        print("=" * 60)
        print(" SolderShop — Circuit Build Finder")
        print("=" * 60)
        print(f" Serving {WEBAPP_DIR}")
        print(f" Open in your browser: {url}")
        print(" Press Ctrl+C to stop the server.")
        print("=" * 60)

        # open the browser shortly after the server starts
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping server...")
            httpd.shutdown()


if __name__ == "__main__":
    main()

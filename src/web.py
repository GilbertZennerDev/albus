"""albus – Webserver (Sockets). Wird nur von `serve PORT` geladen, sonst nie.

Der Server kennt kein albus: er nimmt Anfragen an, ruft `dispatch(method, path, params, cookies)` auf
und schickt (status, content_type, body, stop, location, headers) zurück. Ein Schloss sorgt dafür, dass immer nur
eine Anfrage im Interpreter läuft (die Variablen gehören allen).
"""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

MAX_BODY = 64 * 1024  # größere Formulare werden mit 413 abgelehnt


def split_request(target, body=""):
    """'/hello?name=Ann' + Formulartext -> ('/hello', {'name': 'Ann'}); Formularwerte gewinnen."""
    parts = urlsplit(target)
    params = {k: v[-1] for k, v in parse_qs(parts.query, keep_blank_values=True).items()}
    params.update({k: v[-1] for k, v in parse_qs(body, keep_blank_values=True).items()})
    return parts.path or "/", params


def read_cookies(header):
    """'a=1; b=2' -> {'a': '1', 'b': '2'} (Werte URL-dekodiert)."""
    jar = {}
    for part in header.split(";"):
        name, sep, value = part.strip().partition("=")
        if sep and name:
            jar[name] = unquote(value)
    return jar


def make_server(host, port, dispatch):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "albus"
        protocol_version = "HTTP/1.1"

        def reply(self, status, ctype, body, send_body=True, location=None, headers=()):
            data = body if isinstance(body, bytes) else str(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            if location:
                self.send_header("Location", location)
            for key, value in headers:  # z.B. Set-Cookie (albus prüft Namen und Werte)
                self.send_header(key, value)
            self.end_headers()
            if send_body:
                self.wfile.write(data)

        def handle_request(self, method):
            body = ""
            if method == "POST":
                try:
                    size = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    size = -1
                if size < 0 or size > MAX_BODY:
                    self.close_connection = True
                    return self.reply(413, "text/plain; charset=utf-8", "413 zu gross")
                body = self.rfile.read(size).decode("utf-8", "replace")
            path, params = split_request(self.path, body)
            with lock:
                status, ctype, data, stop, location, headers = dispatch(method, path, params, read_cookies(self.headers.get("Cookie", "")))
            self.reply(status, ctype, data, send_body=(self.command != "HEAD"), location=location, headers=headers)
            if stop:
                threading.Thread(target=self.server.shutdown, daemon=True).start()

        def do_GET(self):
            self.handle_request("GET")

        def do_HEAD(self):
            self.handle_request("GET")

        def do_POST(self):
            self.handle_request("POST")

        def log_message(self, fmt, *args):  # kein Lärm auf stderr; albus druckt selbst, was nötig ist
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server

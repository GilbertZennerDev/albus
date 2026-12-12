"""Webserver, Sitzungen, Cookies und SQLite: der Teil von albus, der Seiten ausliefert."""
import html
import json
import mimetypes
import os
import re
import secrets
import sys
from urllib.parse import quote, unquote as unquote_url

import dbx
from values import AlbusError, JsonText, Quit, Redirect, Safe, Thing, json_value, raw_text, record


SESSION_MAX = 1000
COOKIE_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
SESSION_COOKIE = "albus_sid"
WEBPAGE = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'><title>{title}</title>"
           "<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem;color:#222}}"
           "input,textarea,button{{font:inherit;padding:.4rem;margin:.2rem 0}}pre{{white-space:pre-wrap}}</style></head>"
           "<body>{body}</body></html>")


class WebMixin:
    # ---------- Webserver [vorläufig] ----------
    def param(self, name):
        """param NAME: Wert aus Adresse oder Formular, "" wenn es ihn nicht gibt. Immer HTML-sicher."""
        return Safe(html.escape(str(self.req["params"].get(str(name), "")).replace("\r", ""), quote=True))

    def json_from(self, text):
        """json_from TEXT: JSON lesen -> record / list / Text / Zahl."""
        try:
            return json_value(json.loads(str(text)))
        except ValueError as e:
            raise AlbusError(f"json_from: das ist kein gültiges JSON ({e})")

    def cookie(self, name):
        """cookie NAME: Wert, den der Browser geschickt hat ("" wenn keiner). Immer HTML-sicher."""
        return Safe(html.escape(self.req["cookies"].get(str(name), ""), quote=True))

    def put_cookie(self, name, value):
        if not COOKIE_NAME.fullmatch(name):
            raise AlbusError(f"set_cookie: der Name '{name}' ist nicht erlaubt (nur Buchstaben, Zahlen, _ und -)")
        self.req["out"].append(("Set-Cookie", f"{name}={quote(str(value), safe='')}; Path=/; SameSite=Lax; HttpOnly"))

    def set_cookie(self, name, value):
        """set_cookie NAME and WERT: der Browser merkt sich den Wert (HttpOnly, nur für diese Seite)."""
        self.put_cookie(str(name), value)

    def session(self, create):
        sid = self.req["cookies"].get(SESSION_COOKIE, "")
        if sid in self.sessions:
            return self.sessions[sid]
        if not create:
            return {}
        sid = secrets.token_urlsafe(24)
        while len(self.sessions) >= SESSION_MAX:
            del self.sessions[next(iter(self.sessions))]
        self.sessions[sid] = {}
        self.req["cookies"][SESSION_COOKIE] = sid
        self.put_cookie(SESSION_COOKIE, sid)
        return self.sessions[sid]

    def session_set(self, name, value):
        """session_set NAME and WERT: für diesen Besucher merken (bis der Server endet)."""
        self.session(True)[str(name)] = value

    def session_get(self, name):
        """session_get NAME: gemerkter Wert dieses Besuchers, "" wenn nichts da ist."""
        return self.session(False).get(str(name), "")

    def session_clear(self):
        """session_clear: alles vergessen, was über diesen Besucher gemerkt wurde."""
        self.sessions.pop(self.req["cookies"].get(SESSION_COOKIE, ""), None)

    def match_route(self, path):
        """Pfad -> (Funktion, Werte aus dem Pfad). Genaue Pfade gewinnen; "/user/:id" passt auf "/user/5"."""
        if path in self.routes:
            return self.routes[path], {}
        parts = path.split("/")
        for pattern, name in self.routes.items():
            pp = pattern.split("/")
            if ":" not in pattern or len(pp) != len(parts):
                continue
            found = {}
            for want, got in zip(pp, parts):
                if want.startswith(":"):
                    if not got:
                        break
                    found[want[1:]] = unquote_url(got)
                elif want != got:
                    break
            else:
                return name, found
        return None, {}

    def webpage(self, title, body):
        """webpage TITEL and INHALT: fertige HTML-Seite mit schlichtem Stil (Titel wird gesichert, INHALT ist dein HTML)."""
        return WEBPAGE.format(title=html.escape(str(title)), body=body)

    def db_open(self, path):
        """db_open "app.db": SQLite-Datei im Projektordner öffnen (":memory:" = nur im Speicher). [vorläufig]"""
        try:
            self.db = dbx.Database(path, self.base_dir)
        except (ValueError, OSError) as e:
            raise AlbusError(str(e))
        return ""

    def _db(self):
        if getattr(self, "db", None) is None:
            raise AlbusError('zuerst db_open "app.db" aufrufen')
        return self.db

    def sql_run(self, sql, values):
        """sql_run "INSERT ... VALUES (?, ?)" and WERTE: ändert Daten; Werte nur über ? (nie in den Text kleben). Ergebnis: neue id bzw. Zahl der Zeilen."""
        try:
            return self._db().run(sql, raw_text(values))
        except ValueError as e:
            raise AlbusError(str(e))

    def sql_rows(self, sql, values):
        """sql_rows "SELECT ... WHERE x = ?" and WERTE: Ergebnis ist eine list aus records."""
        try:
            return Thing(record(r) for r in self._db().rows(sql, raw_text(values)))
        except ValueError as e:
            raise AlbusError(str(e))

    def sql_name(self, name):
        """sql_name TEXT: gibt den Namen zurück, wenn er als Tabellen-/Spaltenname sicher ist; sonst Fehler."""
        try:
            return dbx.identifier(name)
        except ValueError as e:
            raise AlbusError(str(e))

    def own_path(self, path):
        """own_path "/pfad": der Pfad selbst, wenn er zu einer eigenen Seite führt; sonst Fehler (nie fremde Adressen,
        nie javascript:). Für Links und Formulare in Paketen wie ui. [vorläufig]"""
        path = str(path)
        if not path.startswith("/") or path.startswith("//") or "\\" in path or "\n" in path or "\r" in path:
            raise AlbusError(f"nur eigene Seiten (\"/pfad\") sind erlaubt, nicht '{path}'")
        return path

    def redirect(self, path):
        """redirect "/pfad": der Browser lädt danach diese Seite (nur eigene Pfade)."""
        raise Redirect(self.own_path(path))

    def share(self, folder):
        """share "ordner": Dateien daraus werden unter ihrem Namen ausgeliefert (/style.css), nie etwas außerhalb."""
        if not os.path.isdir(str(folder)):
            raise AlbusError(f"share: Ordner '{folder}' gibt es nicht")
        self.share_root = os.path.realpath(str(folder))

    def shared_file(self, path):
        """(Typ, Bytes) einer Datei aus dem share-Ordner oder None."""
        if not self.share_root or "\x00" in path or "\\" in path or ":" in path or path.endswith("/"):
            return None
        full = os.path.realpath(os.path.join(self.share_root, path.lstrip("/")))
        try:
            inside = os.path.commonpath([self.share_root, full]) == self.share_root
        except ValueError:
            inside = False
        if not inside or not os.path.isfile(full):
            return None
        kind = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind.endswith(("javascript", "json")):
            kind += "; charset=utf-8"
        with open(full, "rb") as f:
            return kind, f.read()

    def web_text(self, status, value):
        text = "" if value is None else str(value)
        if isinstance(value, JsonText):
            kind = "application/json"
        else:
            kind = "text/html" if text.lstrip().startswith("<") else "text/plain"
        return status, kind + "; charset=utf-8", text, False, None

    def web_dispatch(self, method, path, params, cookies=None):
        """Eine Anfrage beantworten: (Status, Typ, Inhalt, Server-beenden?, Weiterleitung, Kopfzeilen).
        Ein Fehler stoppt den Server nie."""
        self.req = {"method": method, "path": path, "params": dict(params), "cookies": dict(cookies or {}), "out": []}
        return self.web_answer(path) + (list(self.req["out"]),)

    def web_answer(self, path):
        try:
            name, found = self.match_route(path)
            self.req["params"].update(found)  # Werte aus dem Pfad gewinnen gegen ?a=b
            if name is None:
                found = self.shared_file(path)
                if found:
                    return 200, found[0], found[1], False, None
                if "not_found" in self.funcs:
                    return self.web_text(404, self.call("not_found", []))
                return self.web_text(404, "404 not found")
            args = [self.param(p) for p in self.funcs[name][0]]  # Parameter = gleichnamiger Wert der Anfrage
            return self.web_text(200, self.call(name, args))
        except Redirect as r:
            return 303, "text/plain; charset=utf-8", "", False, r.location
        except Quit:
            return 200, "text/plain; charset=utf-8", "bye", True, None
        except Exception as e:  # ein Fehler in einer Seite = Seite 500, der Server läuft weiter
            msg = str(e)[7:] if str(e).startswith("albus: ") else (str(e) or e.__class__.__name__)
            print(f"albus: page {path}: {msg}", file=sys.stderr, flush=True)
            return 500, "text/plain; charset=utf-8", f"500 error in page: {msg}", False, None

    def serve(self, port):
        """serve PORT: Webserver starten (wartet bis Strg+C oder bis eine Seite `exit` sagt). Port 0 = freier Port.
        Mit ALBUS_WEB_REQUESTS="GET /;GET /hi?name=Ann" werden nur diese Anfragen gespielt und gedruckt (Tests)."""
        if not isinstance(port, int) or not 0 <= port <= 65535:
            raise AlbusError(f"serve braucht eine Portnummer von 0 bis 65535, nicht '{port}'")
        for path, name in self.routes.items():
            if name not in self.funcs:
                raise AlbusError(f'on path "{path}" zeigt auf "{name}", das gibt es nicht')
        fake = os.environ.get("ALBUS_WEB_REQUESTS")
        if fake is not None:
            from web import split_request
            jar = {}  # Cookies, die der falsche Browser behält
            for item in filter(None, (x.strip() for x in fake.split(";"))):
                method, target = item.split(None, 1)
                status, kind, body, stop, where, heads = self.web_dispatch(method, *split_request(target), jar)
                for key, val in heads:
                    if key == "Set-Cookie":
                        pair = val.split(";")[0]
                        jar[pair.split("=")[0]] = unquote_url(pair.split("=", 1)[1])
                print(f"{item} -> {status}" + (f" {where}" if where else "")
                      + (" [json]" if kind.startswith("application/json") else ""))
                if body:
                    print(body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
                if stop:
                    break
            return
        from web import make_server
        server = make_server(os.environ.get("ALBUS_WEB_HOST", "127.0.0.1"), port, self.web_dispatch)
        print(f"albus: serving on http://{server.server_address[0]}:{server.server_address[1]}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()

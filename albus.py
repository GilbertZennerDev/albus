"""albus – Interpreter (Stufe 2).

Kann: prog, init (as such / as f()), fn (mit Parametern), Aufrufe ohne Klammern
(auch verschachtelt), write [bigtext] X to console, return [typ from] X,
save VALUE as NAME, add X to Y [lest be Z], loop A and B, exec F, load, cinput,
#-Kommentare. Alles klein geschrieben.
Aufruf: python albus.py datei.alb
"""
import contextlib
import copy
import csv
import datetime
import difflib
import html
import io
import json
import math
import os
import random
import re
import socket
import subprocess
import sys
import time
import urllib.request
import dbx
import lang
import operator
from screenmixin import ARROWS, ScreenMixin, SimCar
from syntax import (HEADS, NUMBER, STEPS, block_lines, logical_lines, save_as_index, scan, string_end, strip_comment,
                    tokens, unquote)
from values import (AlbusError, Asset, Assets, Break, Cancel, JsonText, Quit, Ref, Safe, Such, Thing, json_text, kind_of,
                    kind_word, numtext, pair, raw_text, record, relate, type_kind)
from webmixin import WebMixin

TYPES = ("text", "buffer", "bigtext", "bigdata", "thing", "list", "record")
LIB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")
PACKAGES_HOME = os.environ.get("ALBUS_PACKAGES") or os.path.join(os.path.expanduser("~"), ".albus", "packages")


def package_main(folder):
    """Die Einstiegsdatei eines Paketordners: `main` aus albus.json, sonst main.alb (muss im Paketordner liegen)."""
    main = "main.alb"
    try:
        with open(os.path.join(folder, "albus.json"), encoding="utf-8") as f:
            main = str(json.load(f).get("main", main))
    except (OSError, ValueError, AttributeError):
        pass
    path = os.path.realpath(os.path.join(folder, main))
    inside = os.path.normcase(path).startswith(os.path.normcase(os.path.realpath(folder)) + os.sep)
    return path if inside and os.path.isfile(path) else None


def find_package(name, base):
    """`use NAME`: erst albus_packages\\NAME ab dem Ordner der Datei nach oben, dann das globale Paketverzeichnis,
    dann lib\\NAME.alb. Gibt (Datei, Basisordner, Anzeigename, Schlüssel) oder None."""
    roots, d = [], os.path.realpath(base)
    while True:
        roots.append((os.path.join(d, "albus_packages"), "albus_packages"))
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    roots.append((PACKAGES_HOME, "Pakete"))
    for root, label in roots:
        folder = os.path.join(root, name)
        main = package_main(folder) if os.path.isdir(folder) else None
        if main:
            return main, os.path.dirname(main), f"{label}\\{name}\\{os.path.basename(main)}", ("pkg", os.path.normcase(main))
        single = os.path.join(root, name + ".alb")
        if os.path.isfile(single):
            real = os.path.realpath(single)
            return real, os.path.dirname(real), f"{label}\\{name}.alb", ("pkg", os.path.normcase(real))
    lib = os.path.join(LIB_DIR, name + ".alb")
    if os.path.isfile(lib):
        return lib, LIB_DIR, f"lib\\{name}.alb", ("lib", name)
    return None
KEYSETS = {"BASIC": ("return", "space", "up", "down", "left", "right")}  # einfache Steuertasten
REPEAT = re.compile(r"\s+x(\d+)(?:\s+and\s+start\s+with\s+(-?\d+))?\s*$")


if os.environ.get("ALBUS_SEED"):  # feste Zufallszahlen zum Testen
    random.seed(os.environ["ALBUS_SEED"])


OPS = (("less", "than"), ("more", "than"), ("equal", "to"), ("lt",), ("mt",), ("equals",), ("equal",), ("is", "not"), ("is",), ("be",))
OPNAME = {"less": "lt", "more": "mt", "lt": "lt", "mt": "mt"}


# Erstes Wort -> Methode von Albus (siehe exec_line)
STATEMENTS = {
    "write": "st_write", "cancel": "st_return", "return": "st_return", "save": "st_save", "on": "st_on",
    "expect": "do_expect", "break": "st_break", "init": "do_init", "add": "do_add", "loop": "st_loop",
    "exec": "st_exec", "if": "do_if", "delete": "st_delete", "set": "st_set", "get": "st_get",
    "up": "st_step", "down": "st_step", "mult": "st_step", "div": "st_step",
}
_OTHER = object()


class Albus(ScreenMixin, WebMixin):
    def __init__(self):
        self.funcs = {}      # name -> (params, body_lines)
        self.defaults = {}   # name -> {Parameter: Standardwert}: fn NAME with A "text", B 5 [vorläufig]
        self.refparams = {}  # name -> Namen der Parameter, die als Verweis (ref) übergeben werden [vorläufig]
        self.builtins = {"load": 1, "cinput": 0, "exit": 0, "compare": 2, "random": 2, "number": 1, "fill": 1}
        self.g = {}          # globale Variablen (z. B. die aus prog)
        self.triggers = {}   # Textwert -> Funktion (aus "as such as f()")
        self.screen = False  # eigener Terminal-Bildschirm aktiv?
        self.progs = {}      # prog mit Parametern: name -> (params, body_lines)
        self.keymap = {}     # Tastenname -> Funktion (aus "on key X do f")
        self.world = None    # aktuelles Level (load_level), für move/turn/show_view
        self.force_window = False  # `open_window` im Programm: Fenster immer, auch ohne Terminal
        self.window = None   # echtes Fenster (cubewin.py), wird beim ersten show_view geöffnet
        self.raw = False     # Byte-Modus (read_stdin/put) schon eingeschaltet?
        self.routes = {}     # Webpfad -> Funktion (aus `on path "/x" do f`) [vorläufig]
        self.base_dir = os.getcwd()  # Ordner des Hauptprogramms (für `use "datei.alb"`)
        self.link = None     # Verbindung zum Gerät (connect)
        self.loops = 0       # wie viele Schleifen laufen gerade (für `break`)
        self.share_root = None  # Ordner für statische Dateien (`share "public"`)
        self.req = {"method": "", "path": "", "params": {}, "cookies": {}, "out": []}  # die Anfrage, die gerade läuft
        self.sessions = {}   # Sitzungs-Nummer -> {Name: Wert} (nur im Speicher, höchstens SESSION_MAX) [vorläufig]
        self.native = {      # Name -> (Anzahl Argumente, Python-Funktion) [vorläufig]
            "plus": (2, lambda a, b: operator.add(*pair(a, b))), "minus": (2, lambda a, b: operator.sub(*pair(a, b))), "times": (2, lambda a, b: operator.mul(*pair(a, b))),
            "over": (2, lambda a, b: self.over(*pair(a, b))), "sin": (1, lambda a: math.sin(math.radians(a))),
            "cos": (1, lambda a: math.cos(math.radians(a))), "sqrt": (1, self.sqrt),
            "floor": (1, lambda a: math.floor(a)), "round": (2, self.round_to),
            "load_level": (1, self.load_level), "move": (1, self.move), "turn": (1, self.turn),
            "open_window": (0, self.open_window), "show_view": (0, self.show_view), "play": (1, self.play), "keypress": (0, self.keypress),
            "cell": (2, self.cell), "start_frame": (0, self.start_frame),
            "draw_column": (5, self.draw_column), "show_frame": (0, self.show_frame),
            "player_x": (0, lambda: round(self.need_world().x, 6)),
            "player_y": (0, lambda: round(self.need_world().y, 6)),
            "player_angle": (0, lambda: round(self.need_world().angle % 360, 2)),
            # Bytes und Rohtext (für Scanner wie lib\lexer.alb) [vorläufig]
            "read_stdin": (0, self.read_stdin), "numbers_of": (1, self.numbers_of),
            "text_of": (3, self.text_of), "put": (1, self.put_raw),
            # Webserver (web.py, lib\web.alb) [vorläufig]
            "serve": (1, self.serve), "share": (1, self.share), "redirect": (1, self.redirect),
            "param": (1, self.param), "request_path": (0, lambda: self.req["path"]),
            "request_method": (0, lambda: self.req["method"]),
            "json_of": (1, lambda v: JsonText(json_text(v))), "json_from": (1, self.json_from),
            "session_set": (2, self.session_set), "session_get": (1, self.session_get),
            "session_clear": (0, self.session_clear), "set_cookie": (2, self.set_cookie), "cookie": (1, self.cookie),
            "webpage": (2, self.webpage), "own_path": (1, self.own_path),
            # Datenbank + Passwörter (SQLite, nur Standardbibliothek) [vorläufig]
            "db_open": (1, self.db_open), "sql_run": (2, self.sql_run), "sql_rows": (2, self.sql_rows),
            "sql_name": (1, self.sql_name), "password_hash": (1, lambda p: dbx.password_hash(raw_text(p))),
            "password_ok": (2, lambda p, h: 1 if dbx.password_ok(raw_text(p), h) else 0), "random_token": (0, dbx.token),
            "join": (2, lambda a, b: str(a) + str(b)),
            # Fernsteuerung (Arduino/ESP32 per Kabel oder WLAN) [vorläufig]
            "connect": (1, self.connect), "send": (1, self.send), "wait": (1, self.wait),
            "disconnect": (0, self.disconnect),
            # Alltagswörter: Web, Dateien, Programme, Zeit, Text [vorläufig]
            "change_dir": (1, self.change_dir), "current_dir": (0, os.getcwd),
            "word_of": (2, lambda t, n: (str(t).split() + [""] * int(n))[int(n) - 1] if int(n) > 0 else ""),
            "rest_of": (2, lambda t, n: " ".join(str(t).split()[max(int(n) - 1, 0):])),
            "part_of": (3, lambda t, sep, n: (str(t).split(str(sep)) + [""] * int(n))[int(n) - 1] if int(n) > 0 else ""),
            "parts_in": (2, lambda t, sep: len(str(t).split(str(sep)))),
            "before_of": (2, lambda t, sep: str(t).partition(str(sep))[0]),
            "after_of": (2, lambda t, sep: str(t).partition(str(sep))[2]),
            "line_of": (2, lambda t, n: (str(t).splitlines() + [""] * int(n))[int(n) - 1] if int(n) > 0 else ""),
            "lines_in": (1, lambda t: len(str(t).splitlines())),
            "starts_with": (2, lambda t, p: "yes" if str(t).startswith(str(p)) else "no"),
            "store_file": (2, self.store_file),
            "fetch": (1, self.fetch), "run_command": (1, self.run_command), "run_live": (1, self.run_live), "append_file": (2, self.append_file),
            "file_exists": (1, lambda n: "yes" if os.path.exists(str(n)) else "no"),
            "today": (0, lambda: datetime.date.today().isoformat()),
            "now": (0, lambda: datetime.datetime.now().strftime("%H:%M:%S")),
            "timestamp": (0, lambda: int(time.time())), "csv_from": (1, self.csv_from),
            "upper": (1, lambda t: str(t).upper()), "lower": (1, lambda t: str(t).lower()),
            "trim": (1, lambda t: str(t).strip()), "replace": (3, lambda t, a, b: str(t).replace(str(a), str(b))),
            "contains": (2, lambda t, p: "yes" if str(p) in str(t) else "no"),
        }
        self.builtins.update({n: a for n, (a, _) in self.native.items()})

    # ---------- Fernsteuerung: connect / send / wait [vorläufig] ----------
    def connect(self, where):
        """connect "COM3" (Kabel, braucht pyserial) oder connect "192.168.4.1:8080" (WLAN, TCP). Danach send "text"."""
        self.disconnect()
        where = str(where)
        if where == "sim":
            self.link = SimCar(self.need_world())
            self.show_sim()
            return ""
        host, _, port = where.rpartition(":")
        try:
            if host and port.isdigit():
                self.link = socket.create_connection((host, int(port)), timeout=5)
            else:
                try:
                    import serial
                except ImportError:
                    raise AlbusError("Für Kabel (COM/tty) fehlt pyserial: pip install pyserial")
                self.link = serial.Serial(where, 115200, timeout=2)
                time.sleep(2)  # Arduinos starten beim Öffnen neu
        except OSError as e:
            raise AlbusError(f"connect '{where}' klappt nicht: {e}")
        return ""

    def send(self, text):
        """Eine Zeile an das Gerät schicken (mit Zeilenende)."""
        if self.link is None:
            raise AlbusError("send ohne connect: erst connect \"COM3\" oder connect \"192.168.4.1:8080\"")
        if isinstance(self.link, SimCar):
            self.link.command(text)
            return ""
        data = (str(text) + "\n").encode("utf-8")
        try:
            (self.link.sendall if isinstance(self.link, socket.socket) else self.link.write)(data)
        except OSError as e:
            raise AlbusError(f"send klappt nicht: {e}")
        return ""

    def disconnect(self):
        if self.link is not None:
            try:
                self.link.close()
            except OSError:
                pass
            self.link = None
        return ""

    def wait(self, seconds):
        """wait 0.5 = eine halbe Sekunde warten."""
        if not isinstance(seconds, (int, float)) or seconds < 0 or seconds > 3600:
            raise AlbusError(f"wait nimmt Sekunden zwischen 0 und 3600, nicht '{seconds}'")
        if isinstance(self.link, SimCar):
            self.run_sim(seconds)
            return ""
        time.sleep(seconds)
        return ""

    # ---------- Alltagswörter [vorläufig] ----------
    def fetch(self, url):
        """fetch "https://..." = der Text der Webseite (höchstens 10 s, 2 MB)."""
        url = str(url)
        if not url.startswith(("http://", "https://")):
            raise AlbusError(f"fetch braucht eine Adresse mit http:// oder https://, nicht '{url}'")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "albus"}), timeout=10) as r:
                return r.read(2_000_000).decode("utf-8", "replace")
        except Exception as e:
            raise AlbusError(f"fetch: {url} nicht erreichbar ({e})") from None

    def change_dir(self, path):
        """change_dir "ordner": in den Ordner wechseln; Ergebnis leer, sonst der Grund (für eine Shell). [vorläufig]"""
        try:
            os.chdir(os.path.expanduser(str(path)) or os.path.expanduser("~"))
        except OSError as e:
            return f"{path}: {e.strerror}"
        return ""

    def run_command(self, text):
        """run_command "dir" = ein Programm der Maschine starten, Ergebnis = seine Ausgabe (höchstens 30 s)."""
        try:
            r = subprocess.run(str(text), shell=True, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            raise AlbusError(f"run_command: '{text}' war nach 30 Sekunden nicht fertig") from None
        out = r.stdout.decode("utf-8", "replace") + (r.stderr.decode("utf-8", "replace") if r.returncode else "")
        return out.replace("\r\n", "\n")

    def run_live(self, text):
        """run_live "python" = ein Programm mit echter Tastatur und echtem Bildschirm starten (es darf Eingaben lesen). Ergebnis = sein Endcode."""
        sys.stdout.flush()
        try:
            return subprocess.call(str(text), shell=True)
        except KeyboardInterrupt:
            return 130

    def store_file(self, text, name):
        """store_file "text" "datei" = die Datei neu schreiben (Altes ist weg)."""
        with open(str(name), "w", encoding="utf-8", newline="\n") as f:
            f.write(str(text))
        return ""

    def append_file(self, text, name):
        """append_file "text" "datei" = hinten an die Datei anhängen (sie wird bei Bedarf angelegt)."""
        with open(str(name), "a", encoding="utf-8") as f:
            f.write(str(text))
        return ""

    def csv_from(self, text):
        """csv_from TEXT: CSV lesen (erste Zeile = Namen) -> list aus records."""
        rows = csv.DictReader(io.StringIO(str(text)))
        return Thing(record({k: v for k, v in r.items() if k is not None}) for r in rows)

    def show_sim(self):
        world = self.link.world
        if self.window_for(world):
            self.window.show(world, self.g)
        elif self.live():
            self.draw(world.render(int(self.g.get("view_width", 40)), int(self.g.get("view_height", 16))) + "\n", None)

    def run_sim(self, seconds):
        """Das Auto fährt `seconds` Sekunden mit dem letzten Befehl; mit Fenster in Echtzeit, sonst sofort."""
        car, dt = self.link, 0.04
        show = self.window_for(car.world) or self.live()
        t = 0.0
        while t < seconds - 1e-9:
            step = min(dt, seconds - t)
            car.step(step)
            t += step
            if show:
                self.show_sim()
                time.sleep(step)
        if not show:
            print(car.world.render(int(self.g.get("view_width", 40)), int(self.g.get("view_height", 16))))

    # ---------- Programm einlesen und starten ----------
    def raw_io(self):
        """Bytes und Rohtext [vorläufig]: fremde Bytes (kein gültiges UTF-8) laufen unverändert durch (Ersatzzeichen)."""
        if not self.raw:
            self.raw = True
            try:
                sys.stdout.reconfigure(errors="surrogateescape")
            except AttributeError:
                pass

    def read_stdin(self):
        """read_stdin: alle Bytes von stdin als bigdata (Zahlen 0-255). [vorläufig]"""
        self.raw_io()
        return Thing(sys.stdin.buffer.read())

    def numbers_of(self, text):
        """numbers_of "1 2 3": Zahlen aus einem Text als bigdata. [vorläufig]"""
        try:
            return Thing(int(x) for x in str(text).split())
        except ValueError:
            raise AlbusError(f"numbers_of braucht ganze Zahlen: '{text}'") from None

    def text_of(self, data, first, last):
        """text_of D and A and B: die Bytes A bis B (ab 0, beide inklusive) als Text; B < A gibt "". [vorläufig]"""
        if not isinstance(data, Thing):
            raise AlbusError("text_of braucht ein thing mit Zahlen")
        if last < first:
            return ""
        if not (isinstance(first, int) and isinstance(last, int) and 0 <= first and last < len(data)):
            raise AlbusError(f"text_of {first} bis {last} gibt es nicht (das thing hat {len(data)} items)")
        try:
            return bytes(data[first:last + 1]).decode("utf-8", "surrogateescape")
        except ValueError:
            raise AlbusError("text_of braucht Zahlen von 0 bis 255") from None

    def put_raw(self, text):
        """put X: gibt X aus, ohne Zeilenumbruch. [vorläufig]"""
        self.raw_io()
        sys.stdout.write(str(text))
        sys.stdout.flush()

    def expand(self, src, seen, src_name=None, base=None):
        """`use NAME` wird durch den Inhalt von lib/NAME.alb ersetzt, `use "datei.alb"` durch die eigene Datei
        (Pfad ab dem Ordner der Datei, die das `use` schreibt); jede Datei nur einmal, mit Einrückung."""
        out = []  # (Zeile, Ort)-Paare; der Ort ("Zeile 3 in lib\x.alb") gehört in Fehlermeldungen
        base = base or self.base_dir
        code = lang.detect(src)
        if src_name is None:
            lang.set_error_lang(code)  # die Hauptdatei bestimmt die Sprache der Fehlermeldungen  # `#lang de` in der ersten Zeile: Wörter dieser Datei erst ins Englische übersetzen [vorläufig]
        for raw, n in logical_lines(src, src_name):
            where = f"Zeile {n}" + (f" in {src_name}" if src_name else "")
            try:
                raw = lang.translate_line(raw, code, string_end)
            except lang.LangError as e:
                raise AlbusError(str(e), where)
            m = re.fullmatch(r'use\s+("[^"\n]*"|\S+)', strip_comment(raw).strip())
            if not m:
                out.append((raw, where))
                continue
            arg = m.group(1)
            if arg.startswith('"'):  # use "datei.alb" [vorläufig]
                label = unquote(arg)
                path = os.path.realpath(os.path.join(base, label))
                key, sub_base, shown = ("file", os.path.normcase(path)), os.path.dirname(path), label
                if not os.path.isfile(path):
                    raise AlbusError(f"Datei '{label}' gibt es nicht ({path})", where)
            else:
                if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", arg):
                    raise AlbusError(f"'{arg}' ist kein Paketname (erlaubt: Buchstaben, Ziffern, _ und -)", where)
                found = find_package(arg, base)  # [vorläufig] Pakete: albus_packages, global, lib
                if not found:
                    raise AlbusError(f"Paket oder Bibliothek '{arg}' gibt es nicht (gesucht: albus_packages, {PACKAGES_HOME}, lib)", where)
                path, sub_base, shown, key = found
            if key in seen:
                continue
            seen.add(key)
            with open(path, encoding="utf-8") as f:
                sub = self.expand(f.read(), seen, shown, sub_base)
            indent = raw[:len(raw) - len(raw.lstrip())]
            out.extend((indent + line, w) for line, w in sub)
        return out

    def check(self, lines):
        """Der Parser-Schritt: prüft jede Zeile auf ihre Form, bevor irgendetwas läuft."""
        test_ind = None  # Einrückung des test-Blocks, in dem wir gerade sind
        for ind, text, where in lines:
            if test_ind is not None and ind <= test_ind:
                test_ind = None
            if scan(text)[1] >= 0:
                raise AlbusError(f"ein Text mit \" wird nie geschlossen (\\\" schreibt ein \" im Text): {text}", where)
            t = tokens(text)
            if not t:
                continue
            head, bad = t[0], None
            if head == "for" and (t[1:2] == ["each"] and (len(t) < 5 or t[3] != "in" or t[-1] == ":" and len(t) < 6)
                                  or t[1:2] != ["each"] and (len(t) < 3 or t[-1] != ":")):
                bad = "for geht nur als 'for each NAME in WERT:' oder 'for ANZAHL:'"
            elif head in STEPS and head not in self.funcs and (len(t) < (3 if head in ("mult", "div") else 2) or t[1] in ("to", "from")):
                bad = f"{head} geht nur als '{head} NAME" + (" ZAHL'" if head in ("mult", "div") else " [ZAHL]'")
            elif head == "test" and not (len(t) == 3 and t[1].startswith('"') and t[2] == ":"):
                bad = 'test geht nur als test "Name":'
            elif head == "expect" and test_ind is None:
                bad = 'expect gehört in einen test-Block (test "Name":)'
            elif head == "expect" and not any(x in ("equal", "lt", "mt") for x in t[2:-1]):
                bad = "expect geht nur als 'expect X equal Y' (oder lt / mt statt equal)"
            elif head == "break" and len(t) > 1:
                bad = "break steht allein in einer Zeile"
            elif head == "write" and len(t) < 2:
                bad = "write braucht etwas zum Ausgeben"
            elif head == "if":
                segs, cur = [], []
                for tok in t[1:] + ["lest"]:
                    if tok == "lest":
                        segs.append(cur)
                        cur = []
                    else:
                        cur.append(tok)
                for seg in segs:
                    if "do" not in seg:
                        if not seg:
                            bad = "vor der Aktion fehlt die Bedingung"
                    elif seg.index("do") == len(seg) - 1:
                        bad = "nach 'do' fehlt die Aktion"
                    elif seg.index("do") == 0:
                        bad = "vor 'do' fehlt die Bedingung"
            elif head == "save" and (t[2:4] == ["as", "such"] or t[2:5] == ["as", "copy", "of"]):
                pass
            elif head == "save" and not ("to" in t or save_as_index(t) > 0):
                bad = "save braucht 'save WERT as NAME' oder 'save WERT to ZIEL'"
            elif head == "save" and len(t) < 4:
                bad = "save ist unvollständig"
            elif head == "add" and ("to" not in t or t.index("to") in (1, len(t) - 1)):
                bad = "add braucht 'add X to Y'"
            elif head == "set" and (t[2:3] != ["plus"] or len(t) < 4):
                bad = "set geht nur als 'set X plus Y'"
            elif head == "loop" and t[1:2] == ["until"] and "equals" not in t:
                bad = "loop until braucht 'equals' (loop until X equals Y:)"
            elif head == "loop" and "with" in t and (t.index("with") < 2 or t.index("with") + 1 >= len(t)):
                bad = "loop braucht 'loop GRENZE with NAME:'"
            elif head == "loop" and len(t) < 2:
                bad = "loop braucht mindestens eine Funktion"
            elif head in ("init", "fn", "exec") and len(t) < (3 if head == "init" else 2):
                bad = f"{head} ist unvollständig"
            elif head == "on" and t[1:2] == ["key"] and len(t) < 4:
                bad = "on key braucht eine Taste und eine Aktion"
            elif head == "on" and t[1:2] == ["path"] and not (len(t) == 5 and t[2].startswith('"') and t[3] == "do"):
                bad = 'on path geht nur als on path "/pfad" do FUNKTION'
            elif head == "get" and (t[2:5] != ["as", "such", "from"] or len(t) < 6):
                bad = "get geht nur als 'get NAME as such from ORDNER'"
            elif head == "delete" and t[1:3] != ["last", "of"]:
                bad = "delete geht nur als 'delete last of X'"
            if bad:
                raise AlbusError(f"{bad}: {text}", where)
            if head == "test":
                test_ind = ind

    def check_names(self, lines):
        """Zeile beginnt mit einem unbekannten Wort, das fast so heißt wie ein bekanntes: fast sicher ein Tippfehler.
        Absichtlich vorsichtig: ohne ähnlichen Namen wird nichts gemeldet (kein Fehlalarm)."""
        known = set(self.funcs) | set(self.builtins) | set(self.native) | HEADS | set(TYPES) | set(self.progs)
        local = set()
        for _, text, _ in lines:
            t = tokens(text)
            if len(t) > 3 and t[-2] == "as":
                local.add(t[-1])
            elif t[:1] == ["save"] and save_as_index(t) > 0:
                local.update(x for x in t[save_as_index(t) + 1:] if x != ",")
            if t[1:2] == ["="]:
                local.add(t[0])
            elif t[:1] == ["save"] and t[2:4] == ["as", "such"]:
                local.add(t[1])
            if t[:1] in (["init"], ["fn"], ["prog"]):
                local.update(t[1:])
            elif t[:2] == ["for", "each"]:
                local.add(t[2])
            elif t[:1] == ["get"]:
                local.add(t[1])
        known |= local
        for _, text, where in lines:
            t = tokens(text)
            if t and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", t[0]) and t[0] not in known:
                near = difflib.get_close_matches(t[0], sorted(p for p in known if p.isidentifier()), 1, 0.75)
                if near:
                    raise AlbusError(f"'{t[0]}' kenne ich nicht. Meintest du '{near[0]}'?: {text}", where)

    def step(self, text, where, env):
        """Eine Zeile ausführen; Python-Fehler werden zu albus-Meldungen mit Zeilenangabe."""
        try:
            m = REPEAT.search(text)  # `move "east" x2`, `write n to console x20 and start with 0` [vorläufig]
            if not m:
                return self.exec_line(text, env)
            text, count = text[:m.start()], int(m.group(1))
            counter = next((w for w in tokens(text)[1:] if re.fullmatch(r"[a-z_]\w*", w) and w not in HEADS and w not in self.funcs
                            and w not in ("to", "console", "and", "with", "as", "then")), None) if m.group(2) else None
            for i in range(count):
                if counter:
                    self.put(counter, int(m.group(2)) + i, env)
                self.exec_line(text, env)
            return
        except AlbusError as e:
            e.where = e.where or where
            raise
        except KeyError as e:
            raise AlbusError(f"'{e.args[0]}' kenne ich nicht", where) from None
        except FileNotFoundError as e:
            raise AlbusError(f"Datei '{e.filename}' gibt es nicht", where) from None
        except IndexError:
            raise AlbusError(f"in dieser Zeile fehlt etwas: {text}", where) from None
        except (NameError, SyntaxError, ValueError, TypeError, OSError) as e:
            msg = str(e)
            raise AlbusError(msg[7:] if msg.startswith("albus: ") else msg, where) from None

    def prepare(self, src, name=None, path=None):
        """Alles vor dem Start: use auflösen, Formen prüfen, Funktionen einsammeln, Tippfehler-Namen suchen."""
        self.base_dir = os.path.dirname(os.path.realpath(path)) if path else os.getcwd()  # `use "datei.alb"` zählt ab hier
        seen = {("file", os.path.normcase(os.path.realpath(path)))} if path else set()
        try:
            lines = block_lines(self.expand(src, seen, name))
            self.check(lines)
            self.collect(lines)
            self.check_names(lines)
        except AlbusError as e:
            self.hint_lang(e, src, name)
            raise
        return lines

    def hint_lang(self, e, src, name):
        """Ohne `#lang`, aber Wörter einer anderen Sprache: Tipp an die Meldung hängen [vorläufig]."""
        guess = lang.guess(src) if name is None else None
        if guess and "Tipp: das sieht nach" not in e.msg:
            e.msg += f" (Tipp: das sieht nach {guess[1]} aus - schreibe '#lang {guess[0]}' in die erste Zeile)"

    def tests_in(self, lines):
        out, i = [], 0
        while i < len(lines):
            t = tokens(lines[i][1])
            if t[:1] == ["test"]:
                j = self.skip_block(lines, i)
                out.append((unquote(t[1]), lines[i][2], lines[i + 1:j]))
                i = j
            else:
                i += 1
        return out

    def run_tests(self, lines):
        """Jeden test-Block für sich ausführen (ohne Hauptteil). Je Test: name, line, ok, msg, calls, out."""
        results = []
        for name, where, body in self.tests_in(lines):
            buf, msg, bad_where = io.StringIO(), None, where
            calls = sorted({x for _, text, _ in body for x in tokens(text) if x in self.funcs})
            self.loops = 0
            with contextlib.redirect_stdout(buf):
                try:
                    self.exec_body(body, {})
                except AlbusError as e:
                    msg, bad_where = e.msg, e.where or where
                except Cancel:
                    msg = "cancel gehört in eine Funktion"
                except Quit:
                    msg = "das Programm hat exit gerufen"
                except RecursionError:
                    msg = "zu viele Aufrufe ineinander (ruft sich eine Funktion endlos selbst?)"
            m = re.fullmatch(r"Zeile (\d+)", bad_where or "")
            results.append({"name": name, "line": int(m.group(1)) if m else None, "ok": msg is None, "msg": msg,
                            "calls": calls, "out": buf.getvalue()})
        return results

    def do_expect(self, t, env):
        """expect X equal Y (oder lt / mt): stimmt der Vergleich nicht, ist der Test rot."""
        left, pos = self.expr(t, 1, env)
        if pos >= len(t) or t[pos] not in ("equal", "lt", "mt"):
            raise AlbusError("expect geht nur als 'expect X equal Y' (oder lt / mt statt equal)")
        right, _ = self.expr(t, pos + 1, env)
        if relate(left, right) != t[pos]:
            show = lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, str) else str(v)
            word = {"equal": "gleich", "lt": "kleiner als", "mt": "größer als"}[t[pos]]
            raise AlbusError(f"erwartet {word} {show(right)}, bekam {show(left)}")

    def run(self, src, name=None, path=None):
        lines = self.prepare(src, name, path)
        try:
            self.exec_top(lines)
        except (Quit, KeyboardInterrupt):
            pass
        except Cancel:
            raise AlbusError("cancel gehört in eine Funktion")
        except AlbusError as e:
            self.hint_lang(e, src, name)
            raise
        finally:
            self.leave_screen()

    def skip_block(self, lines, i):
        ind = lines[i][0]
        j = i + 1
        while j < len(lines) and lines[j][0] > ind:
            j += 1
        return j

    def collect(self, lines):
        i = 0
        while i < len(lines):
            text = lines[i][1]
            if tokens(text)[:1] == ["test"]:
                i = self.skip_block(lines, i)
            elif text.startswith("fn "):
                head = tokens(text[3:])
                params = []
                if len(head) > 1 and head[1] == "with":
                    params, refs, nxt = [], set(), False
                    for t in head[2:]:
                        if t == "ref":
                            nxt = True
                        elif params and (t[0] == '"' or re.fullmatch(r"-?\d+(?:\.\d+)?", t)):  # Standardwert hinter dem Parameter
                            self.defaults.setdefault(head[0], {})[params[-1]] = unquote(t) if t[0] == '"' else float(t) if "." in t else int(t)
                        elif t not in (",", ":", "and"):
                            params.append(t)
                            if nxt:
                                refs.add(t)
                            nxt = False
                    if refs:
                        self.refparams[head[0]] = refs
                j = self.skip_block(lines, i)
                body = lines[i + 1:j]
                self.funcs[head[0]] = (params, self.specialize(head[0], params, body, lines[i][2]) or body)
                i = j
            else:
                i += 1

    def specialize(self, name, params, body, where):
        """`mult3 with x: a = 3` nach `mult with a and x: a*x`: eine Funktion, die nur Parameter einer früheren festlegt.
        Die frühere ist die, deren Parameter genau die neuen plus die festgelegten sind. Sonst None (normale Funktion). [vorläufig]"""
        if not body or any(tokens(text)[1:2] != ["="] for _, text, _ in body):
            return None
        fixed = {}
        for _, text, _ in body:
            t = tokens(text)
            if len(t) != 3 or t[0] in params:
                return None
            fixed[t[0]] = t[2]  # ein Wert: Zahl, Text oder Name
        for base in reversed(list(self.funcs)):
            if base != name and set(self.funcs[base][0]) == set(params) | set(fixed) and len(self.funcs[base][0]) == len(params) + len(fixed):
                args = [fixed.get(p, p) for p in self.funcs[base][0]]
                return [(body[0][0], base + " " + " and ".join(args), where)]
        return None

    def exec_top(self, lines):
        """Top-Level und prog-Inhalt; fn-Blöcke werden übersprungen."""
        i = 0
        while i < len(lines):
            text = lines[i][1]
            if text.startswith("fn ") or tokens(text)[:1] == ["test"]:
                i = self.skip_block(lines, i)
            elif text.startswith("prog ") and " with " in text:  # prog NAME with a, b: läuft erst bei exec NAME
                head = tokens(text[5:])
                params = [x for x in head[2:] if x not in (",", ":", "and")]
                j = self.skip_block(lines, i)
                self.progs[head[0]] = (params, lines[i + 1:j])
                i = j
            elif text.startswith("prog "):
                i += 1  # Kopfzeile; der Inhalt läuft flach weiter
            elif tokens(text)[:1] == ["for"] or tokens(text)[:2] == ["loop", "until"] or (tokens(text)[:1] == ["loop"] and "with" in tokens(text)):  # Schleife im Hauptteil
                j = self.skip_block(lines, i)
                self.exec_body(lines[i:j], self.g)
                i = j
            else:
                self.step(text, lines[i][2], self.g)
                i += 1

    def exec_body(self, body, env):
        """Führt Zeilen aus; `loop until X equals Y:` hat einen eingerückten Block.
        Ergebnis = Wert der letzten Zeile (so liefert eine Funktion ihr Ergebnis, ohne `return`). [vorläufig]"""
        i, last = 0, None
        while i < len(body):
            ind, text, where = body[i]
            t = tokens(text)
            if t[:2] == ["loop", "until"] or (t[:1] == ["loop"] and "with" in t):
                j = self.skip_block(body, i)
                if t[:2] == ["loop", "until"]:
                    cond = [x for x in t[2:] if x != ":"]
                else:  # loop LIMIT with N: = init counter N + loop until N equals LIMIT [vorläufig]
                    w = t.index("with")
                    if w < 2 or w + 2 > len(t) or (w + 2 < len(t) and t[w + 2] != ":"):
                        raise AlbusError("loop braucht 'loop GRENZE with NAME:'", where)
                    self.do_init(["init", "counter", t[w + 1]], env)
                    cond = [t[w + 1], "equals"] + [x for x in t[1:w] if x != ":"]
                self.loops += 1
                try:
                    while not self.holds(cond, env):
                        self.exec_body(body[i + 1:j], env)
                except Break:
                    pass
                finally:
                    self.loops -= 1
                i, last = j, None
            elif t[:2] == ["for", "each"]:  # for each X in Y: ... [vorläufig]
                j = self.skip_block(body, i)
                self.for_each(t, body[i + 1:j], where, env)
                i, last = j, None
            elif t[:1] == ["for"]:  # for N: ... läuft N-mal [vorläufig]
                j = self.skip_block(body, i)
                self.for_times(t, body[i + 1:j], where, env)
                i, last = j, None
            else:
                last = self.step(text, where, env)
                i += 1
        return last

    def for_times(self, t, block, where, env):
        """for N: führt den Block N-mal aus (N = Zahl, Name oder Rechnung)."""
        var = None
        if "with" in t[1:]:  # for N with n: n zählt 0, 1, 2 ...
            w = t.index("with")
            if w < 2 or w + 1 >= len(t):
                raise AlbusError("for braucht 'for N with NAME:'", where)
            var, t = t[w + 1], t[:w] + t[w + 2:]
        count, _ = self.expr([x for x in t[1:] if x != ":"], 0, env)
        if isinstance(count, bool) or not isinstance(count, (int, float)):
            raise AlbusError(f"for braucht eine Zahl, nicht '{count}'", where)
        self.loops += 1
        try:
            for k in range(int(count)):
                if var:
                    self.put(var, k, env)
                self.exec_body(block, env)
        except Break:
            pass
        finally:
            self.loops -= 1

    def for_each(self, t, block, where, env):
        """for each X in Y: ein Durchlauf pro Zeile (text), Zahl (bigdata), Eintrag (cursor/list) oder Dateiname (Sammlung)."""
        name = t[2]
        value, _ = self.expr([x for x in t[4:] if x != ":"], 0, env)
        if isinstance(value, str):
            items = value.split(chr(10))
            items = items[:-1] if items and items[-1] == "" else items
            if isinstance(value, Safe):
                items = [Safe(x) for x in items]
        elif isinstance(value, Thing) and not len(value) and value.fields:
            items = list(value.fields)
        elif isinstance(value, (dict, list)):
            items = list(value)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            items = [value]  # eine Zahl ist ein thing mit einem Eintrag [vorläufig]
        else:
            raise AlbusError(f"for each geht über Text, thing oder Sammlung, nicht über '{value}'", where)
        self.loops += 1
        try:
            for item in items:
                self.put(name, item, env)
                self.exec_body(block, env)
        except Break:
            pass
        finally:
            self.loops -= 1

    def holds(self, cond, env):
        """Bedingung der Form: X equals Y"""
        left, pos = self.expr(cond, 0, env)
        right, _ = self.expr(cond, pos + 1, env)  # pos zeigt auf "equals"
        return left == right

    def read_key(self):
        """Wartet auf eine Taste und liefert ihren Namen (return, space, up, ..., ctrl_x, a)."""
        if self.window:
            return self.window.read_key()
        if not (self.live() and "cursor" not in self.g):
            try:
                line = input()  # ohne Terminal: eine Zeile = eine Taste, leer = return
            except EOFError:
                raise Quit()
            return line.strip() or "return"
        import msvcrt
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            return ARROWS.get(msvcrt.getwch(), "other")
        if ch == "\x03":
            raise Quit()
        return {"\r": "return", "\n": "return", " ": "space"}.get(
            ch, "ctrl_" + chr(ord(ch) + 96) if ord(ch) < 32 else ch)

    # ---------- Variablen ----------
    def get(self, name, env):
        if name in env:
            v = env[name]
        elif name in self.g:
            v = self.g[name]
        elif "." in name and self.has(name.split(".", 1)[0], env):  # sammlung.datei.endung
            base, key = name.split(".", 1)
            coll = self.get(base, env)
            if not isinstance(coll, Assets):
                raise NameError(f"albus: '{base}' ist keine Sammlung")
            if key not in coll:
                raise NameError(f"albus: '{key}' gibt es in {base} nicht (da sind: {coll})")
            return coll[key]
        else:
            raise NameError(f"albus: '{name}' kenne ich nicht")
        return v.get() if isinstance(v, Ref) else v

    def has(self, name, env):
        if name in env or name in self.g:
            return True
        return "." in name and self.has(name.split(".", 1)[0], env)

    def bigdata(self, name, env, lift=False):
        v = self.get(name, env)
        if lift and isinstance(v, (int, float)) and not isinstance(v, bool):
            return Thing([v])  # lesen: eine Zahl ist ein thing mit item 0 [vorläufig]
        if not isinstance(v, Thing):
            raise AlbusError(f"'{name}' ist kein thing (nur ein thing hat items)")
        return v

    def index(self, num, data, name):
        """item N of DATA zählt ab 0 [vorläufig]."""
        if not isinstance(num, int) or not 0 <= num < len(data):
            raise AlbusError(f"item {num} gibt es in {name} nicht (es hat {len(data)}, gezählt ab 0)")
        return num

    def fach_get(self, key, v, name):
        """`field K of X` und `value|items|fields|formats of X`: jeder Wert ist ein Objekt mit Fächern. [vorläufig]"""
        if key == "value":
            return (v[0] if v else "") if isinstance(v, Thing) else v  # value of X = item 0
        if key == "items":
            return v if isinstance(v, Thing) else Thing([v])
        if key == "fields":
            return record(v.fields) if isinstance(v, Thing) else record()
        if key == "formats":
            return record(v.formats) if isinstance(v, Such) else record()
        if isinstance(v, Such):
            return v.formats.get(key) or (str(v).replace("_", " ").title() if key in ("name", "title") else "")
        if not isinstance(v, Thing):
            raise AlbusError(f"'{name}' hat kein Fach '{key}' (es ist kein thing)")
        return v.fields.get(key, "")

    def fach_set(self, key, v, value, name):
        if isinstance(v, Such):
            v.formats[key] = value
        elif isinstance(v, Thing):
            if key == "items":
                v[:] = list(value)
            else:
                v.fields[key] = value
        else:
            raise AlbusError(f"'{name}' ist kein thing, es hat keine Fächer")

    def put(self, name, value, env, init=False):
        store = self.g if name not in env and name in self.g else env
        if isinstance(store.get(name), Ref):  # Parameter ist ein Verweis: das echte Original ändern
            store[name].set(value)
        else:
            if not init and name in store:
                value = self.typed(name, store[name], value)
            store[name] = value

    def typed(self, name, old, value):
        """Ein Name behält seinen Typ (Zahl, Text, thing). Zahl-Text wird zur Zahl, ein thing mit einem Eintrag nimmt den Wert als item 0. [vorläufig]"""
        ko, kn = type_kind(old), type_kind(value)
        if ko is None or kn is None or ko == kn:
            return value
        if ko == "number" and kn == "text" and numtext(value) is not value:
            return numtext(value)
        if ko == "thing" and kn != "thing":
            if len(old) == 1 and not old.fields:
                old[0] = value
                return old
            raise AlbusError(f"'{name}' ist ein thing mit {len(old)} Einträgen: sag welcher, zum Beispiel 'save {kind_word(value)} to item 0 of {name}'")
        raise AlbusError(f"'{name}' ist {kind_word(old, True)} und bleibt es: {kind_word(value, True)} passt nicht")

    def arg(self, fname, k, t, pos, env, atom=False):
        """Ein Argument lesen; steht für den k-ten Parameter `ref`, wird die echte Variable übergeben (wie & in C++). [vorläufig]"""
        params = self.funcs.get(fname, ([],))[0]
        if k < len(params) and params[k] in self.refparams.get(fname, ()):
            if pos >= len(t) or not self.has(t[pos], env) or isinstance(t[pos], str) and t[pos][:1] in "\"0123456789-":
                raise AlbusError(f"{fname}: '{params[k]}' ist ein ref und braucht eine Variable, keinen Wert")
            return self.ref(t[pos], env), pos + 1
        return self.atom(t, pos, env) if atom else self.expr(t, pos, env)

    def ref(self, name, env):
        """Verweis auf die echte Variable `name` (unbekannter Name = Fehler)."""
        self.get(name, env)
        if isinstance(env.get(name), Ref):
            return env[name]
        return Ref(env if name in env else self.g, name)

    # ---------- Anweisungen ----------
    def exec_line(self, text, env):
        t = tokens(text)
        if not t:
            return
        head = t[0]
        if t[1:2] == ["="] and head not in HEADS:  # NAME = WERT: wie `save WERT as NAME` [vorläufig]
            self.put(head, self.do_if(t[2:], env) if t[2:3] == ["if"] else self.expr(t, 2, env)[0], env)
            return
        name = STATEMENTS.get(head)
        if name is not None and not (head in STEPS and head in self.funcs):
            done = getattr(self, name)(t, env)
            if done is not _OTHER:
                return done
        if len(t) > 2 and t[0] in TYPES and t[1] == "from":  # TYPE from X: der Typ wird einmal genannt, nicht geprüft
            t = t[2:]
        return self.expr(t, 0, env)[0]

    # Eine Methode pro Anweisung; exec_line wählt sie über STATEMENTS nach dem ersten Wort.
    # _OTHER = "das ist doch keine Anweisung", dann wird die Zeile als Ausdruck gelesen.
    def st_write(self, t, env):
        to = len(t) - 1 - t[::-1].index("to") if "to" in t else len(t)  # ohne "to": Konsole
        rest = t[1:to]
        if "lest" in rest:
            picked = self.pick(rest, env)
            if picked is not None:
                print(picked)
            return
        if rest[:1] == ["bigtext"]:  # bigtext = zeilenweise ausgeben
            rest = rest[1:]
        vals, pos = [], 0  # "and" zwischen zwei Werten = ein Leerzeichen
        while pos < len(rest):
            part, pos = self.expr(rest, pos, env)
            vals.append(str(part))
            if pos < len(rest) and rest[pos] == "and":
                pos += 1
        value = " ".join(vals)
        if self.live() and rest != t[1:to]:  # bigtext im Terminal: neu zeichnen
            cur = self.g.get("cursor", [0, 0])
            self.draw(str(value), cur)
        else:
            print(str(value).rstrip("\n"))

    def st_return(self, t, env):  # return/cancel [WERT]: die Funktion sofort verlassen; WERT darf ein Ternär sein (if ... lest chaos ...), dessen Zweige auch cancel sein dürfen [vorläufig]
        if t[1:2] != ["if"] and t[-2:] == ["or", "not"] and "if" in t[2:-2]:  # return WERT if BEDINGUNG or not: nur zurückgeben, wenn die Bedingung stimmt, sonst weiter [vorläufig]
            k = t.index("if", 2)
            if not self.cond_true(t[k + 1:-2], env):
                return None
            t = t[:k]
        raise Cancel(None if len(t) < 2 else self.do_if(t[1:], env) if t[1] == "if" else self.expr(t, 1, env)[0])

    def st_save(self, t, env):
        if t[2:4] == ["as", "such"]:  # save NAME as such [as KEY: "Text" ...] [vorläufig]
            self.put(t[1], self.such(t[1], t[4:], env), env)
        elif t[2:5] == ["as", "copy", "of"] and len(t) >= 6:  # save Y as copy of X [with a = 1, b = 2]: Kopie mit einzelnen Änderungen [vorläufig]
            src = self.get(t[5], env)
            new = copy.deepcopy(src)
            if len(t) > 6:
                if t[6] != "with":
                    raise AlbusError(f"nach 'copy of {t[5]}' erwarte ich 'with', nicht '{t[6]}'")
                pos = 7
                while pos < len(t):
                    if t[pos] == ",":
                        pos += 1
                        continue
                    if pos + 1 >= len(t) or t[pos + 1] != "=":
                        raise AlbusError(f"in 'with' erwarte ich 'NAME = WERT', nicht '{' '.join(t[pos:])}'")
                    key = t[pos]
                    value, pos = self.expr(t, pos + 2, env)
                    self.fach_set(key, new, value, t[1])
            self.put(t[1], new, env)
        elif "to" not in t:  # save WERT as NAME (WERT darf ein Ternär sein: save if ... as NAME)
            a = save_as_index(t)
            if a < 0:
                raise SyntaxError("albus: save braucht 'save WERT as NAME'")
            v = t[1:a]
            value = self.do_if(v, env) if v[:1] == ["if"] else self.expr(v, 0, env)[0]
            for name in t[a + 1:]:  # save WERT as A, B: derselbe Wert für mehrere Namen [vorläufig]
                if name != ",":
                    self.put(name, value, env)
        else:  # save X to "datei" | save X to NAME as file | save X to NAME
            k = t.index("to")
            value, _ = self.expr(t[1:k], 0, env)
            target = t[k + 1:]
            if target[0] == "item" and "of" in target:  # save X to item N of DATA [vorläufig]
                num, p = self.expr(target, 1, env)
                data = self.bigdata(target[p + 1], env)
                data[self.index(num, data, target[p + 1])] = value
                return
            if target[0] == "field" and "of" in target and not self.has("field", env):  # save X to field K of RECORD [vorläufig]
                key, p = self.expr(target, 1, env)
                self.fach_set(str(key), self.get(target[p + 1], env), value, target[p + 1])
                return
            if target[0] == "line" and "of" in target and not self.has("line", env):  # save X to line N of TEXT [vorläufig]
                num, p = self.expr(target, 1, env)
                name = target[p + 1]
                old = str(self.get(name, env))
                lines = old.split("\n")
                count = len(lines) - 1 if lines[-1] == "" else len(lines)
                if not isinstance(num, int) or not 0 <= num < count:
                    raise AlbusError(f"line {num} gibt es in {name} nicht (es hat {count}, gezählt ab 0)")
                lines[num] = str(value)
                self.put(name, "\n".join(lines), env)
                return
            ext = None  # ... as file as md: Endung anhängen
            if len(target) >= 4 and target[-4:-2] == ["as", "file"] and target[-2] == "as":
                ext, target = target[-1], target[:-2]
            if target[0].startswith('"') or target[-2:] == ["as", "file"]:
                fname, _ = self.expr(target, 0, env)
                if ext and not str(fname).endswith("." + ext):
                    fname = f"{fname}.{ext}"
                with open(fname or "untitled.txt", "w", encoding="utf-8") as f:
                    f.write(str(value))
            else:  # ohne Anführungszeichen und ohne "as file": Variable setzen
                self.put(target[0], value, env)

    def st_on(self, t, env):
        if t[1] == "path":  # on path "/x" do FUNC: eine Webseite [vorläufig]
            self.routes[unquote(t[2])] = t[4]
        elif t[1] == "key" and "do" in t:  # on key NAME do FUNC
            self.keymap[t[2]] = (t[4], None) if len(t) == 5 else (" ".join(t[4:]), env)  # ein Name oder eine ganze Zeile
        elif t[1] == "key":  # on key BASIC up count: eine Taste abwarten
            keys = KEYSETS.get(t[2], (t[2],))
            while True:
                if self.read_key() in keys:
                    self.exec_line(" ".join(t[3:]), env)
                    break
        else:
            return _OTHER

    def st_break(self, t, env):
        if not self.loops:
            raise AlbusError("break gehört in eine Schleife (for each / loop until)")
        raise Break()

    def st_loop(self, t, env):
        names = [x for x in t[1:] if x not in ("and", ",")]
        while True:
            for n in names:
                self.call(n, [])

    def st_exec(self, t, env):  # exec NAME [werte...]
        args, pos = [], 2
        while pos < len(t):
            if t[pos] in (",", "and"):
                pos += 1
                continue
            part, pos = self.arg(t[1], len(args), t, pos, env)
            args.append(part)
        if t[1] in self.progs:  # prog: Parameter als Globals setzen, Inhalt flach ausführen
            params, body = self.progs[t[1]]
            for n, v in zip(params, args):
                self.g[n] = v
            self.exec_top(body)
        else:
            self.call(t[1], args)

    def st_delete(self, t, env):
        if t[1:3] != ["last", "of"]:
            return _OTHER
        # delete last of X [vorläufig]
        lines = str(self.get(t[3], env)).split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        if lines:
            lines.pop()
        new = "\n".join(lines) + ("\n" if lines else "")
        self.put(t[3], new, env)
        cur = self.g.get("cursor")
        if isinstance(cur, list):
            cur[0], cur[1] = new.count("\n"), 0

    def st_set(self, t, env):  # set TARGET plus VALUE: ändert das echte TARGET (wie add) [vorläufig]
        self.do_add(["add", *t[3:], "to", t[1]], env)

    def st_get(self, t, env):  # get NAME as such from FOLDER: Sammlung aller Dateien des Ordners [vorläufig]
        folder, _ = self.expr(t, 5, env)
        self.g[t[1]] = self.read_folder(str(folder))

    def st_step(self, t, env):  # up/down/mult/div X [N]: X = X + N, - N, * N, / N (ohne N: 1) [vorläufig]
        amount = self.expr(t, 2, env)[0] if len(t) > 2 else 1
        self.put(t[1], self.call(STEPS[t[0]], [self.get(t[1], env), amount]), env)

    def do_if(self, t, env):
        """if A lt B do X lest A equal B do Y lest chaos do Z   (lt/mt/equal oder less than/more than/equal to)
        `do` nimmt eine Anweisung (ein Funktionsname allein ist auch eine). Die erste passende läuft. [vorläufig]"""
        segs, cur = [], []
        for tok in t[1:]:
            if tok == "lest":
                segs.append(cur)
                cur = []
            else:
                cur.append(tok)
        segs.append(cur)
        for n, seg in enumerate(segs):  # `if a be 1 X elif 2 Y default Z`: ein Zweig ohne eigenes `a be` übernimmt Name und Vergleich vom ersten [vorläufig]
            if "do" in seg:  # `do` ist erlaubt und trennt klar
                k = seg.index("do")
                cond, action = seg[:k], seg[k + 1:]
                hit = cond == ["chaos"] or self.cond_or_carried(cond, segs[0], n, env)
            elif seg[:1] == ["chaos"]:  # ohne `do`: die Bedingung endet, wo der Vergleich fertig ist [vorläufig]
                hit, action = True, seg[1:]
            else:
                try:
                    hit, end = self.cond_eval(seg, env)
                    action = seg[end:]
                except SyntaxError:
                    if n == 0:
                        raise
                    prefix = self.cond_prefix(segs[0], env)
                    hit, end = self.cond_eval(prefix + seg, env)
                    action = seg[end - len(prefix):]
            if hit:
                if not action:
                    raise SyntaxError("albus: nach dem Vergleich fehlt, was passieren soll")
                return self.exec_line(" ".join(action), env)
        return None

    def cond_prefix(self, seg, env):
        """Der Anfang des ersten Zweigs bis hinter das Vergleichswort (`a be`), ohne den Vergleichswert."""
        if "do" in seg:
            seg = seg[:seg.index("do")]
        pos = self.expr(seg, 0, env)[1]
        for op in OPS:
            if tuple(seg[pos:pos + len(op)]) == op:
                return seg[:pos + len(op)]
        raise SyntaxError(f"albus: Vergleich nicht verstanden: {' '.join(seg)}")

    def cond_or_carried(self, cond, first, n, env):
        try:
            return self.cond_true(cond, env)
        except SyntaxError:
            if n == 0:
                raise
            return self.cond_true(self.cond_prefix(first, env) + cond, env)

    def cond_true(self, cond, env):
        return self.cond_eval(cond, env)[0]

    def cond_eval(self, cond, env):
        """Vergleich auswerten: (stimmt es?, Index hinter dem Vergleich)."""
        left, pos = self.expr(cond, 0, env)
        for op in OPS:
            if tuple(cond[pos:pos + len(op)]) == op:
                right, end = self.expr(cond, pos + len(op), env)
                if op == ("is", "not"):  # A is not B [vorläufig]
                    return relate(left, right) != "equal", end
                return relate(left, right) == OPNAME.get(op[0], "equal"), end
        raise SyntaxError(f"albus: Vergleich nicht verstanden: {' '.join(cond)}")

    def pick(self, rest, env):
        """write ConfirmYes lest buffer be No [lest chaos]  [vorläufig]
        Texte heißen Präfix+Antwort (ConfirmYes, ConfirmNo, ConfirmChaos).
        Die Antwort in `buffer` wählt den Text; `chaos` = alles andere; ohne chaos: nichts."""
        prefix, first = re.fullmatch(r"(.*?)([A-Z][a-z0-9]*)", rest[0]).groups()
        answers, var, chaos, i = [first], None, False, rest.index("lest")
        while i < len(rest):
            if rest[i] != "lest":
                i += 1
            elif rest[i + 1] == "chaos":
                chaos, i = True, i + 2
            else:  # lest VAR be ANTWORT
                var = rest[i + 1]
                answers.append(rest[i + 3])
                i += 4
        given = str(self.get(var, env)).strip().lower()
        for a in answers:
            if given == a.lower():
                return self.get(prefix + a, env)
        return self.get(prefix + "Chaos", env) if chaos else None

    def such(self, name, rest, env):
        """`as such` mit Schreibweisen: `as name: "Adam Brown"` -> der Wert bleibt `name`, `field name of X` liefert "Adam Brown"."""
        formats, pos = {}, 0
        while pos < len(rest):
            if rest[pos] != "as" or rest[pos + 2:pos + 3] != [":"] or pos + 3 >= len(rest):
                raise AlbusError(f"nach 'as such' erwarte ich 'as NAME: \"Text\"', nicht '{' '.join(rest[pos:])}'")
            formats[rest[pos + 1]], pos = self.expr(rest, pos + 3, env)
        return Such(formats.get("name") or name.replace("_", " ").title(), formats)  # write gibt den gespeicherten Text aus: adam_brown -> Adam Brown [vorläufig]

    def do_init(self, t, env):
        # init text NAME [as such] [as FUNC ( )]   |   init cursor NAME [at R , C]
        name = t[2]
        if t[1] == "cursor":
            nums = [int(x) for x in t[3:] if x.isdigit()]
            self.put(name, nums[:2] if len(nums) >= 2 else [0, 0], env, init=True)
            return
        value = 0 if t[1] == "counter" else Thing() if t[1] in ("thing", "bigdata", "list", "record") else ""
        rest = t[3:]
        if t[1] in ("thing", "list", "bigdata", "record") and rest[:1] == ["as"] and rest[:3] != ["as", "list", "with"]:
            raise AlbusError("ein thing hat keinen Typ: nur 'init thing X' oder 'init thing X as list with a, b, c'")
        if t[1] in ("thing", "list", "bigdata") and rest[:3] == ["as", "list", "with"]:  # init thing X as list with [a, b, c] [vorläufig]
            for tok in (x for x in rest[3:] if x != ","):
                value.append(self.expr([tok], 0, env)[0] if self.has(tok, env) or tok[0] == '"' or tok[0].isdigit() else tok)  # ein freies Wort ist es selbst
            self.put(name, value, env, init=True)
            return
        if rest[:2] == ["as", "such"]:
            value = name
            rest = rest[2:]
            if ":" in rest:  # init text X as such as name: "Text": Schreibweisen [vorläufig]
                self.put(name, self.such(name, rest, env), env, init=True)
                return
        if rest[:1] == ["as"] and len(rest) >= 2:
            self.triggers[value] = rest[1]
        self.put(name, value, env, init=True)

    def do_add(self, t, env):
        # add EXPR to TARGET [lest be NAME]
        to = t.index("to")
        value, _ = self.expr(t[1:to], 0, env)
        target = t[to + 1]
        if "lest" in t:
            sentinel = self.get(t[t.index("be") + 1], env)
            if value == sentinel:
                if sentinel in self.triggers:
                    self.call(self.triggers[sentinel], [])
                return
        current = self.get(target, env)
        if isinstance(current, Thing):
            current.append(value)
        elif isinstance(current, str):
            keeps_safe = isinstance(value, Safe) and (current == "" or isinstance(current, Safe))
            current += str(value) + "\n"
            current = Safe(current) if keeps_safe else str(current)  # gesicherter Text bleibt gesichert, solange nur gesicherter dazukommt
            self.put(target, current, env)
            cur = self.g.get("cursor")  # implizit: Cursor wandert hinter den Text
            if isinstance(cur, list):
                cur[0], cur[1] = current.count("\n"), 0
        else:
            self.put(target, current + value, env)

    # ---------- Ausdrücke ----------
    def arity(self, name):
        if name in self.funcs:
            return len(self.funcs[name][0])
        return self.builtins.get(name)

    def expr(self, t, pos, env):
        """Rechnen wie in der Schule: `2 plus 3 times 4` ist 14 (times/over vor plus/minus, von links nach rechts).
        Die Schreibweise davor (`plus 2 and times 3 and 4`) gilt weiter. [vorläufig]"""
        left, pos = self.term(t, pos, env)
        while pos < len(t) and t[pos] in ("plus", "minus") and not self.has(t[pos], env):
            right, nxt = self.term(t, pos + 1, env)
            left, pos = self.call(t[pos], [left, right]), nxt
        return left, pos

    def term(self, t, pos, env):
        left, pos = self.atom(t, pos, env)
        while pos < len(t) and t[pos] in ("times", "over") and not self.has(t[pos], env):
            right, nxt = self.atom(t, pos + 1, env)
            left, pos = self.call(t[pos], [left, right]), nxt
        return left, pos

    def atom(self, t, pos, env):
        tok = t[pos]
        if tok.startswith('"'):
            return unquote(tok), pos + 1
        if NUMBER.fullmatch(tok):
            return (float(tok) if "." in tok else int(tok)), pos + 1
        if tok in ("first", "last") and t[pos + 1:pos + 2] == ["of"] and not self.has(tok, env):
            lines = str(self.get(t[pos + 2], env)).split("\n")
            lines = lines[:-1] if lines[-1] == "" else lines  # first/last of X [vorläufig]
            return (lines[0 if tok == "first" else -1] if lines else ""), pos + 3
        if tok in ("value", "items", "fields", "formats") and t[pos + 1:pos + 2] == ["of"] and not self.has(tok, env):  # value of X [vorläufig]
            return self.fach_get(tok, self.get(t[pos + 2], env), t[pos + 2]), pos + 3
        if tok == "item" and not self.has(tok, env):  # item N of DATA (ab 0) [vorläufig]
            num, p = self.expr(t, pos + 1, env)
            data = self.bigdata(t[p + 1], env, lift=True)
            return data[self.index(num, data, t[p + 1])], p + 2
        if tok == "field" and not self.has(tok, env):  # field K of RECORD: "" wenn es das Feld nicht gibt [vorläufig]
            if t[pos + 2:pos + 3] == ["of"] and re.fullmatch(r"[A-Za-z_]\w*", t[pos + 1]) and not self.has(t[pos + 1], env):
                key, p = t[pos + 1], pos + 2  # field name of X: ein unbekanntes Wort ist der Schlüssel selbst
            else:
                key, p = self.expr(t, pos + 1, env)
            return self.fach_get(str(key), self.get(t[p + 1], env), t[p + 1]), p + 2  # ohne Angabe: adam_brown -> Adam Brown [vorläufig]
        if tok == "size" and t[pos + 1:pos + 2] == ["of"] and not self.has(tok, env):  # size of X [vorläufig]
            v = self.get(t[pos + 2], env)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return 1, pos + 3
            n = len(str(v).split("\n")) - (1 if str(v).endswith("\n") else 0) if isinstance(v, str) else len(v.fields) if isinstance(v, Thing) and not len(v) else len(v)
            return n, pos + 3
        if tok == "line" and not self.has(tok, env):  # line N of X [vorläufig]
            num, p = self.expr(t, pos + 1, env)
            lines = str(self.get(t[p + 1], env)).split("\n")
            return (lines[num] if 0 <= num < len(lines) - 1 else ""), p + 2  # ab 0 [vorläufig]
        if tok == "fill" and not self.has(tok, env) and "fill" not in self.funcs:  # fill TEXT: {name} wird ersetzt [vorläufig]
            template, p = self.expr(t, pos + 1, env)
            return self.fill(str(template), env), p
        if self.has(tok, env):
            return self.get(tok, env), pos + 1
        n = self.arity(tok)
        if n is not None:
            pos += 1
            args = []
            for _ in range(n):
                if pos >= len(t):
                    break  # fehlende Argumente füllt call() aus gleichnamigen Variablen
                if t[pos] in (",", "and"):
                    pos += 1
                val, pos = self.arg(tok, len(args), t, pos, env, True)  # ein Argument = ein Ding: `sqrt 16 plus 1` ist 4 plus 1
                args.append(val)
            return self.call(tok, args), pos
        raise NameError(f"albus: '{tok}' kenne ich nicht{self.suggest(tok, env)}")

    def suggest(self, name, env):
        """' Meintest du X?' wenn ein bekannter Name fast so heißt (Tippfehler)."""
        pool = set(self.funcs) | set(self.builtins) | set(self.progs) | set(self.g) | set(env)
        near = difflib.get_close_matches(str(name), [p for p in pool if p.isidentifier()], 1, 0.75)
        return f". Meintest du '{near[0]}'?" if near else ""

    FIELD = re.compile(r"\{(!?)([A-Za-z_][A-Za-z_0-9.]*)\}")

    def fill(self, template, env):
        """fill TEXT: jedes {name} wird durch den Wert der Variable ersetzt, HTML-sicher (Seiten sind sonst offen für Fremd-HTML);
        {!name} setzt den Wert unverändert ein (für fertiges HTML). Andere Klammern (CSS) bleiben stehen. [vorläufig]"""
        def put_in(m):
            raw = self.get(m.group(2), env)
            value = str(raw)
            return value if m.group(1) or isinstance(raw, Safe) else html.escape(value, quote=True)
        return Safe(self.FIELD.sub(put_in, template))
    def over(self, a, b):
        if b == 0:  # durch 0 wird still durch 0.001 geteilt, kein Fehler [vorläufig]
            b = 0.001
        return a // b if isinstance(a, int) and isinstance(b, int) and a % b == 0 else a / b

    def sqrt(self, a):
        if a < 0:
            raise AlbusError("sqrt einer negativen Zahl geht nicht")
        return math.sqrt(a)

    def round_to(self, a, n):
        return int(round(a)) if n == 0 else round(a, n)

    def read_folder(self, folder):
        """Alle Dateien eines Ordners als Sammlung, benannt nach ihrem lokalen Dateinamen (sortiert)."""
        if not os.path.isdir(folder):
            raise AlbusError(f"Ordner '{folder}' gibt es nicht")
        out = Assets()
        for fn in sorted(os.listdir(folder)):
            if os.path.isfile(os.path.join(folder, fn)):
                out[fn] = Asset(fn, folder.rstrip("/\\") + "/" + fn, kind_of(fn))
        return out


    def call(self, name, args):
        if name in self.funcs and name != "load" and name != "cinput":  # eigene Funktion: gleich ausführen (load/cinput gehen immer vor)
            return self.call_user(name, args)
        if name == "load":
            with open(args[0], encoding="utf-8") as f:
                return f.read()
        if name == "cinput":
            if self.live() and "cursor" in self.g:  # Live nur für Editor-Programme
                return self.live_input()
            try:
                return input()
            except EOFError:
                raise Quit()
        if name == "exit" and name not in self.funcs:
            raise Quit()
        if name == "compare" and name not in self.funcs:
            return relate(args[0], args[1])
        if name == "random" and name not in self.funcs:  # random VON and BIS (beide inklusive)
            return random.randint(int(args[0]), int(args[1]))
        if name == "number" and name not in self.funcs:  # Text -> Zahl, Unsinn wird 0 [vorläufig]
            try:
                return int(str(args[0]).strip())
            except ValueError:
                return 0
        if name in self.native and name not in self.funcs:
            return self.native[name][1](*args)
        return self.call_user(name, args)

    def call_user(self, name, args):
        params, body = self.funcs[name]
        # implizit: fehlende Parameter kommen aus der gleichnamigen Variable
        args, defs = list(args), self.defaults.get(name, {})
        for p in params[len(args):]:  # Standardwert, sonst die gleichnamige Variable
            if p in defs:
                args.append(defs[p])
            elif p in self.g:
                args.append(self.g[p])
            else:
                break
        env = dict(zip(params, args))
        outer, self.loops = self.loops, 0  # ein break in der Funktion gilt nur ihren eigenen Schleifen
        try:
            return self.exec_body(body, env)
        except Cancel as c:
            return c.value
        finally:
            self.loops = outer


def line_of(e):
    m = re.fullmatch(r"Zeile (\d+)", e.where or "")
    return int(m.group(1)) if m else None


def translate_cli(args):
    """`--translate LANG datei.alb`: schreibt die Datei in der Sprache LANG auf den Bildschirm (en = zurück ins Englische). [vorläufig]
    Englischer Code wird übersetzt; eine Datei in anderer Sprache geht erst über en. Geprüft wird per Rückübersetzung."""
    if len(args) != 2:
        sys.exit("Aufruf: python albus.py --translate LANG datei.alb   (LANG: " + ", ".join(lang.available()) + ")")
    code, path = args[0].lower(), args[1]
    try:
        with open(path, encoding="utf-8") as f:
            src = f.read().replace("\r\n", "\n")
    except OSError:
        sys.exit(f"albus: Programmdatei '{path}' gibt es nicht")
    try:
        have = lang.detect(src)
        if have != "en":
            src = lang.back(src, have, string_end)
        if code == "en":
            out = src
        else:
            out = lang.to_lang(src, code, string_end)
            if lang.back(out, code, string_end).strip() != src.strip():
                sys.exit("albus: die Rückübersetzung stimmt nicht, das Ergebnis wäre falsch")
    except lang.LangError as e:
        sys.exit(f"albus: {e}")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(out if out.endswith("\n") else out + "\n")


def main(argv):
    if argv[:1] == ["--translate"]:
        return translate_cli(argv[1:])
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or any(f not in ("--check", "--test", "--json") for f in flags):
        sys.exit("Aufruf: python albus.py datei.alb   (oder: --check datei.alb, --test datei.alb)")
    try:
        with open(args[0], encoding="utf-8") as f:
            program = f.read()
    except OSError:
        sys.exit(f"albus: Programmdatei '{args[0]}' gibt es nicht")
    if "--check" in flags or "--test" in flags:
        a, res, err = Albus(), [], None
        try:
            lines = a.prepare(program, None, args[0])
            if "--test" in flags:
                res = a.run_tests(lines)
        except AlbusError as e:
            err = e
        ok = err is None and all(r["ok"] for r in res)
        if "--json" in flags:
            print(json.dumps({"ok": ok, "error": str(err) if err else None, "line": line_of(err) if err else None, "tests": res}, ensure_ascii=False))
        elif err:
            print(err)
        elif "--test" not in flags:
            print("ok: das Programm ist in Ordnung")
        else:
            for r in res:
                where = f" (Zeile {r['line']})" if r["line"] and not r["ok"] else ""
                print(("ok    " if r["ok"] else "FAIL  ") + r["name"] + where + ("" if r["ok"] else f": {r['msg']}"))
            red = sum(not r["ok"] for r in res)
            print(f"{len(res)} Tests, {red} rot" if res else 'keine Tests (schreibe: test "Name": ... expect X equal Y)')
        sys.exit(0 if ok else 1)
    try:
        Albus().run(program, None, args[0])
    except AlbusError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main(sys.argv[1:])

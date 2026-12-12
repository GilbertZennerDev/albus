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
import mimetypes
import os
import random
import re
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
import dbx
import lang
import operator
from urllib.parse import quote, unquote as unquote_url

TOKEN = re.compile(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\d+[A-Za-z_][A-Za-z_0-9.]*|[A-Za-z_][A-Za-z_0-9.]*|-?\d+(?:\.\d+)?|,|:|\(|\)|\*|/|\+|=')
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
STEPS = {"up": "plus", "down": "minus", "mult": "times", "div": "over"}  # up n 5, down n 5, mult n 5, div n 5
KEYSETS = {"BASIC": ("return", "space", "up", "down", "left", "right")}  # einfache Steuertasten
REPEAT = re.compile(r"\s+x(\d+)(?:\s+and\s+start\s+with\s+(-?\d+))?\s*$")
HEADS = {"write", "save", "cancel", "return", "on", "break", "init", "add", "loop", "exec", "if", "delete", "set", "get",
         "for", "use", "fn", "prog", "test", "expect", "up", "down", "mult", "div", "lest", "do", "chaos", "and"}  # Wörter, mit denen eine Zeile beginnen darf
ARROWS ={"H": "up", "P": "down", "K": "left", "M": "right",
          "G": "home", "O": "end", "S": "delete"}


if os.environ.get("ALBUS_SEED"):  # feste Zufallszahlen zum Testen
    random.seed(os.environ["ALBUS_SEED"])


def relate(a, b):
    """Vergleich als Wort: lt (kleiner), equal (gleich), mt (größer)."""
    try:
        return "lt" if a < b else "mt" if a > b else "equal"
    except TypeError:
        a, b = str(a), str(b)
        return "lt" if a < b else "mt" if a > b else "equal"


OPS = (("less", "than"), ("more", "than"), ("equal", "to"), ("lt",), ("mt",), ("equals",), ("equal",), ("is", "not"), ("is",), ("be",))
OPNAME = {"less": "lt", "more": "mt", "lt": "lt", "mt": "mt"}


class Redirect(Exception):
    """`redirect "/pfad"` in einer Seite: der Browser soll woanders hin (303) [vorläufig]."""
    def __init__(self, location):
        self.location = location


class Break(Exception):
    """`break` in einer Schleife: sie endet sofort [vorläufig]."""


class Quit(Exception):
    pass


SESSION_MAX = 1000
COOKIE_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
SESSION_COOKIE = "albus_sid"
WEBPAGE = ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'><title>{title}</title>"
           "<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem;color:#222}}"
           "input,textarea,button{{font:inherit;padding:.4rem;margin:.2rem 0}}pre{{white-space:pre-wrap}}</style></head>"
           "<body>{body}</body></html>")

class Safe(str):
    """Text, der schon HTML-sicher ist (von param, cookie, fill). `fill` sichert ihn nicht noch einmal; jede Rechnung mit ihm (Zusammensetzen) macht wieder normalen Text."""


class Such(str):
    """Text aus `as such`: der Wert ist sein eigener Name; `formats` hält die Schreibweisen (`as name: "Adam Brown"`), lesbar mit `field name of X`. [vorläufig]"""
    def __new__(cls, name, formats=None):
        self = super().__new__(cls, name)
        self.formats = dict(formats or {})
        return self


class Thing(list):
    """thing: das eine Objekt für alles Zusammengesetzte [vorläufig]. Fächer: `items` (die Liste selbst, ab 0),
    `fields` (Fächer mit Namen). Ein einzelner Wert ist `item 0`. Ersetzt bigdata, list und record."""
    def __init__(self, items=(), fields=None):
        super().__init__(items)
        self.fields = dict(fields or {})

    def __str__(self):
        if self.fields or not self or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in self):
            return json_text(self)
        return " ".join(str(x) for x in self)  # Zahlenreihe


def type_kind(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, Thing):
        return "thing"
    if isinstance(v, str):
        return "text"
    return None


def kind_word(v, article=False):
    k = type_kind(v)
    if article:
        return {"number": "eine Zahl", "text": "ein Text", "thing": "ein thing"}.get(k, "etwas anderes")
    return "WERT"


def one(v):
    """Ein thing mit genau einer Zahl rechnet wie diese Zahl (eine Zahl ist ein thing mit item 0) [vorläufig]."""
    if isinstance(v, Thing) and len(v) == 1 and not v.fields and isinstance(v[0], (int, float)) and not isinstance(v[0], bool):
        return v[0]
    return v


def numtext(v):
    """Text, der wie eine Zahl aussieht ("3", "2.5"), ist beim Rechnen eine Zahl: `plus` ist Mathe, Text kleben macht `join` [vorläufig]."""
    if isinstance(v, str):
        try:
            return int(v.strip())
        except ValueError:
            try:
                return float(v.strip())
            except ValueError:
                return v
    return v


def pair(a, b):
    a, b = one(a), one(b)
    x, y = numtext(a), numtext(b)
    return (x, y) if not isinstance(x, str) and not isinstance(y, str) else (a, b)


def record(d=None):
    return Thing(fields=d or {})


def raw_text(v):
    """Ein Safe-Text (aus param/cookie/fill) ist schon HTML-sicher gemacht. Für die Datenbank und Passwörter zählt der echte
    Text: zurückwandeln, sonst würde beim Anzeigen doppelt gesichert. Listen werden Eintrag für Eintrag behandelt."""
    if isinstance(v, Safe):
        return html.unescape(str(v))
    if isinstance(v, (list, tuple)):
        return [raw_text(x) for x in v]
    return v


class JsonText(str):
    """Ergebnis von `json_of`: eine Seite mit diesem Wert wird als application/json ausgeliefert [vorläufig]."""


def json_text(value):
    def plain(v):
        if isinstance(v, Thing) and v.fields:
            d = {str(k): plain(x) for k, x in v.fields.items()}
            if len(v):
                d["items"] = [plain(x) for x in v]
            return d
        if isinstance(v, dict):
            return {str(k): plain(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [plain(x) for x in v]
        return v if isinstance(v, (int, float, bool, str)) or v is None else str(v)
    return json.dumps(plain(value), ensure_ascii=False)


def json_value(v):
    if isinstance(v, dict):
        return Thing(fields={k: json_value(x) for k, x in v.items()})
    if isinstance(v, list):
        return Thing(json_value(x) for x in v)
    return "" if v is None else v


class Asset:
    """Ein geladenes Ding (Modell, Textur, Ton ...): nur Name, Pfad und Art. Gezeichnet/gespielt wird später."""
    def __init__(self, name, path, kind):
        self.name, self.path, self.kind = name, path, kind

    def __str__(self):
        return self.path


class Assets(dict):
    """Sammlung aus `get NAME as such from FOLDER`: Dateiname (hero.blend) -> Asset. Zugriff: NAME.hero.blend"""
    def __str__(self):
        return " ".join(self)


KINDS = {"model": (".blend", ".obj", ".fbx", ".gltf", ".glb"), "texture": (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".xpm"),
         "sound": (".wav", ".mp3", ".ogg", ".flac"), "level": (".txt", ".cub", ".lvl")}


def kind_of(filename):
    ext = os.path.splitext(filename)[1].lower()
    return next((k for k, exts in KINDS.items() if ext in exts), "file")


WALLS = ("@%#*+=-:.", "O0o*+-:. ", "MWNm+=-:.", "$&8x+-:. ")  # Wandzeichen von nah nach fern, je Wandart 1-4
DIRS = {"N": -90, "E": 0, "S": 90, "W": 180}  # Blickrichtung in Grad (y wächst nach unten)


class World:
    """Ein Level (cub3d-Art: 1-9 = Wand, 0 = Boden, N/E/S/W = Start) und der Spieler darin."""
    def __init__(self, text):
        self.grid = [row for row in text.split("\n") if row.strip()]
        self.x = self.y = None
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                if ch in DIRS and self.x is None:
                    self.x, self.y, self.angle = c + 0.5, r + 0.5, DIRS[ch]
        if self.x is None:
            raise AlbusError("im Level fehlt der Startpunkt (N, E, S oder W)")

    def wall(self, mx, my):
        """0 = frei, sonst die Wandart (außerhalb und Leerraum zählen als Wand 1)."""
        if my < 0 or my >= len(self.grid) or mx < 0 or mx >= len(self.grid[my]):
            return 1
        ch = self.grid[my][mx]
        if ch == "0" or ch in DIRS:
            return 0
        return int(ch) if ch in "123456789" else 1

    def move(self, dist):
        """In kleinen Schritten, damit man auch bei großem dist nie durch eine Wand springt."""
        n = max(1, math.ceil(abs(dist) / 0.1))
        a = math.radians(self.angle)
        dx, dy = math.cos(a) * dist / n, math.sin(a) * dist / n
        pad = 0.2
        for _ in range(n):
            if not self.wall(int(self.x + dx + math.copysign(pad, dx)), int(self.y)):
                self.x += dx
            if not self.wall(int(self.x), int(self.y + dy + math.copysign(pad, dy))):
                self.y += dy

    def casts(self, w):
        """Ein Strahl pro Bildspalte: (Abstand, Seite 0/1, Wandart, Trefferstelle 0..1 an der Wand). Für ASCII und Fenster gleich."""
        a = math.radians(self.angle)
        dirx, diry = math.cos(a), math.sin(a)
        planex, planey = -diry * 0.66, dirx * 0.66  # Sichtfeld ca. 66 Grad
        out = []
        for c in range(w):
            camx = 2 * c / w - 1
            rx, ry = dirx + planex * camx, diry + planey * camx
            mx, my = int(self.x), int(self.y)
            ddx = abs(1 / rx) if rx else 1e30
            ddy = abs(1 / ry) if ry else 1e30
            stepx, sx = (1, (mx + 1 - self.x) * ddx) if rx > 0 else (-1, (self.x - mx) * ddx)
            stepy, sy = (1, (my + 1 - self.y) * ddy) if ry > 0 else (-1, (self.y - my) * ddy)
            side, kind = 0, 0
            for _ in range(64):
                if sx < sy:
                    sx, mx, side = sx + ddx, mx + stepx, 0
                else:
                    sy, my, side = sy + ddy, my + stepy, 1
                kind = self.wall(mx, my)
                if kind:
                    break
            raw = (sx - ddx) if side == 0 else (sy - ddy)
            dist = max(raw, 0.05)
            hit = (self.y + raw * ry) if side == 0 else (self.x + raw * rx)
            hit -= math.floor(hit)
            if (side == 0 and rx > 0) or (side == 1 and ry < 0):
                hit = 1 - hit  # Textur nicht spiegelverkehrt
            out.append((dist, side, kind, hit))
        return out

    def render(self, w, h):
        return ascii_of(self.casts(w), h)


def ascii_of(casts, h):
    """ASCII-Bild aus Spalten (dist, side, kind, hit)."""
    cols = []
    for dist, side, kind, _ in casts:
        ramp = WALLS[(kind - 1) % len(WALLS)] if kind else WALLS[0]
        ch = ramp[min(int(dist * 1.5) + side, len(ramp) - 1)]
        lh = int(h / dist)
        top = max(0, (h - lh) // 2)
        bot = min(h, top + lh)
        cols.append([" "] * top + [ch] * (bot - top) + ["."] * (h - bot))
    return "\n".join("".join(col[r] for col in cols) for r in range(h))


class Ref:
    """Verweis auf eine echte Variable (kein Wert): so ändert `add X to Y` das echte Y."""
    def __init__(self, store, name):
        self.store, self.name = store, name

    def get(self):
        return self.store[self.name]

    def set(self, value):
        self.store[self.name] = value


def edit_line(buf, pos, key):
    """Eine Zeile bearbeiten: liefert (neuer Text, neue Position). Unbekannte Tasten ändern nichts."""
    if key == "left":
        return buf, max(pos - 1, 0)
    if key == "right":
        return buf, min(pos + 1, len(buf))
    if key == "home":
        return buf, 0
    if key == "end":
        return buf, len(buf)
    if key == "delete":
        return buf[:pos] + buf[pos + 1:], pos
    if key == "backspace" and pos:
        return buf[:pos - 1] + buf[pos:], pos - 1
    return buf, pos


class Cancel(Exception):  # cancel [WERT]: raus aus der Funktion, auch aus einem if-Zweig
    def __init__(self, value=None):
        self.value = value


class AlbusError(Exception):
    """Fehler im albus-Programm (nicht im Interpreter): mit Zeilenangabe, ohne Python-Traceback."""
    def __init__(self, msg, where=None):
        super().__init__(msg)
        self.msg, self.where = msg, where

    def __str__(self):
        msg = lang.localize(self.msg)  # `#lang fr|es|pt`: Meldung in der Sprache der Datei, sonst Deutsch [vorläufig]
        where = lang.localize_where(self.where)
        return f"albus: {where}: {msg}" if where else f"albus: {msg}"


_TOKEN_CACHE = {}
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


WORD_ALIAS = {"else": ("lest", "chaos"), "default": ("lest", "chaos"), "elif": ("lest",), "*": ("times",), "/": ("over",), "+": ("plus",)}


def tokens(text):
    """Zeile in Wörter zerlegen; dieselbe Zeile (Schleifen!) wird nur einmal zerlegt. Die Liste ist immer eine frische Kopie."""
    t = _TOKEN_CACHE.get(text)
    if t is None:
        if len(_TOKEN_CACHE) > 20000:
            _TOKEN_CACHE.clear()
        t = _TOKEN_CACHE[text] = [y for x in TOKEN.findall(text) for y in WORD_ALIAS.get(x, (x,))]  # else/default = lest chaos, elif = lest, * / + = times over plus [vorläufig]
    return list(t)


def save_as_index(t):
    """save WERT as A, B: Index des letzten 'as', hinter dem nur Namen (mit Kommas) stehen, sonst -1 [vorläufig]"""
    for a in range(len(t) - 2, 1, -1):
        if t[a] == "as" and t[a + 1] != "," and all(x == "," or re.match(r"\d*[A-Za-z_]", x) for x in t[a + 1:]):
            return a
    return -1


def string_end(s, i):
    """s[i] ist ein '"': Index hinter dem Ende des Textes ("..." mit Escapes oder mit drei Anführungszeichen), -1 wenn er nie endet. [vorläufig]"""
    if s.startswith('"' * 3, i):
        j = s.find('"' * 3, i + 3)
        return -1 if j < 0 else j + 3
    j = i + 1
    while j < len(s):
        if s[j] == "\\" and j + 1 < len(s):
            j += 2
        elif s[j] == '"':
            return j + 1
        else:
            j += 1
    return -1


ESCAPE = re.compile(r'\\(["\\n])')


def unquote(tok):
    r"""Der Wert eines Text-Tokens. In "...": \" wird ", \ wird \, \n wird ein Zeilenumbruch, jeder andere \ bleibt.
    Bei drei Anführungszeichen (mehrzeilig, ohne Escapes): erste Zeile nach dem Anfang und Schlusszeile aus Leerzeichen
    entfallen, die gemeinsame Einrückung wird entfernt. [vorläufig]"""
    if tok.startswith('"' * 3):
        lines = tok[3:-3].split("\n")
        if lines and lines[0].strip() == "":
            lines.pop(0)
        if lines and lines[-1].strip() == "":
            lines.pop()
        pad = min((len(x) - len(x.lstrip()) for x in lines if x.strip()), default=0)
        return "\n".join(x[pad:] for x in lines)
    return ESCAPE.sub(lambda m: "\n" if m.group(1) == "n" else m.group(1), tok[1:-1])


def scan(raw):
    """Läuft über eine Zeile: (Index des Kommentars oder -1, Index eines nie geschlossenen Textes oder -1)."""
    i = 0
    while i < len(raw):
        if raw[i] == '"':
            end = string_end(raw, i)
            if end < 0:
                return -1, i
            i = end
        elif raw[i] == "#" or raw[i:i + 2] == "//":
            return i, -1
        else:
            i += 1
    return -1, -1


def strip_comment(raw):
    comment, _ = scan(raw)
    return raw if comment < 0 else raw[:comment]


def logical_lines(src, name=None):
    """Zeilen des Programms; ein mehrzeiliger Text (drei Anführungszeichen) wird EINE Zeile mit echten Zeilenumbrüchen.
    Liefert (Zeile, Nummer der ersten Zeile)."""
    lines, out, n = src.splitlines(), [], 0
    while n < len(lines):
        line, start = lines[n], n + 1
        n += 1
        while True:
            _, bad = scan(line)
            if bad < 0 or not line.startswith('"' * 3, bad):
                break
            if n >= len(lines):
                raise AlbusError("ein mehrzeiliger Text wird nie geschlossen", f"Zeile {start}" + (f" in {name}" if name else ""))
            line += "\n" + lines[n]
            n += 1
        out.append((line, start))
    return out


def block_lines(pairs):
    """Liefert (Einrückung, Zeile, Ort) ohne Leer- und Kommentarzeilen."""
    out = []
    for raw, where in pairs:
        line = strip_comment(raw).expandtabs(4)  # Tab = bis zu 4 Leerzeichen
        if line.strip():
            ind = len(line) - len(line.lstrip())
            for k, part in split_inline_blocks(line.strip()):
                out.append((ind + 4 * k, part, where))
    merged, i = [], 0
    while i < len(out):  # `save y as copy of x with:` + eingerückte `a = 1`-Zeilen = eine Zeile mit Kommas [vorläufig]
        ind, text, where = out[i]
        if re.match(r"save \w+ as copy of \w+ with:$", text):
            parts, i = [], i + 1
            while i < len(out) and out[i][0] > ind:
                parts.append(out[i][1])
                i += 1
            merged.append((ind, text[:-1] + " " + " , ".join(parts), where))
        else:
            merged.append(out[i])
            i += 1
    return merged


def split_inline_blocks(text):
    """`fn f: for 3 with n: write n` wird zu drei Zeilen, jede eine Stufe tiefer [vorläufig].
    Geschnitten wird nur nach ': ' ausserhalb von Text, und nur wenn der Teil davor mit fn, for, loop oder test beginnt."""
    if '"' * 3 in text:
        return [(0, text)]
    m = re.match(r"([A-Za-z_]\w*) = ([a-z_]\w*(?: and [a-z_]\w*)*): ", text)
    if m:  # `double = n: n*2` = `fn double with n: n*2`: eine Funktion als Wert benennen [vorläufig]
        text = f"fn {m.group(1)} with {m.group(2)}: " + text[m.end():]
    m = re.match(r"([A-Za-z_]\w*) with [^\"]*?:(?:\s|$)", text)
    if m and (m.group(1) not in HEADS or m.group(1) in STEPS):  # `mult with a and x: a*x` = `fn mult with a and x: a*x` [vorläufig]
        text = "fn " + text
    parts, start, quoted = [], 0, False
    for i, ch in enumerate(text):
        if ch == '"':
            quoted = not quoted
        elif ch == ":" and not quoted and text[i + 1:i + 2] == " " and text[i + 2:].strip():
            head = text[start:i].split(None, 1)
            if head and head[0] in ("fn", "for", "loop", "test"):
                parts.append(text[start:i + 1].strip())
                start = i + 1
    parts.append(text[start:].strip())
    out = []
    for k, part in enumerate(parts):  # `A then B` = zwei Befehle auf derselben Stufe [vorläufig]
        out.extend((k, piece) for piece in split_then(part))
    return out


def split_then(text):
    pieces, start, quoted = [], 0, False
    for i, ch in enumerate(text):
        if ch == '"':
            quoted = not quoted
        elif not quoted and text.startswith(" then ", i) and text[start:i].strip():
            pieces.append(text[start:i].strip())
            start = i + 6
    pieces.append(text[start:].strip())
    return [x for x in pieces if x]


class SimCar:
    """Das virtuelle Auto (connect "sim"): versteht dieselben Befehle wie car.ino und fährt im geladenen Level [vorläufig]."""
    SPEED, TURN = 1.0, 90.0  # Kacheln pro Sekunde, Grad pro Sekunde

    def __init__(self, world):
        self.world, self.v, self.w = world, 0.0, 0.0
        world.trail = [(world.x, world.y)]

    def command(self, text):
        k = str(text).strip().upper()
        if k not in ("F", "B", "L", "R", "S"):
            raise AlbusError(f"das Auto kennt F, B, L, R und S, nicht '{text}'")
        self.v = {"F": self.SPEED, "B": -self.SPEED}.get(k, 0.0)
        self.w = {"L": -self.TURN, "R": self.TURN}.get(k, 0.0)

    def step(self, dt):
        w = self.world
        w.angle = round(w.angle + self.w * dt, 6)
        if self.v:
            w.move(self.v * dt)
        if self.v or self.w:
            w.trail.append((w.x, w.y))


class Albus:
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
        elif head == "save" and t[2:4] == ["as", "such"]:  # save NAME as such [as KEY: "Text" ...] [vorläufig]
            self.put(t[1], self.such(t[1], t[4:], env), env)
        elif head == "write":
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
        elif head in ("cancel", "return"):  # return/cancel [WERT]: die Funktion sofort verlassen; WERT darf ein Ternär sein (if ... lest chaos ...), dessen Zweige auch cancel sein dürfen [vorläufig]
            if t[1:2] != ["if"] and t[-2:] == ["or", "not"] and "if" in t[2:-2]:  # return WERT if BEDINGUNG or not: nur zurückgeben, wenn die Bedingung stimmt, sonst weiter [vorläufig]
                k = t.index("if", 2)
                if not self.cond_true(t[k + 1:-2], env):
                    return None
                t = t[:k]
            raise Cancel(None if len(t) < 2 else self.do_if(t[1:], env) if t[1] == "if" else self.expr(t, 1, env)[0])
        elif head == "save" and t[2:5] == ["as", "copy", "of"] and len(t) >= 6:  # save Y as copy of X [with a = 1, b = 2]: Kopie mit einzelnen Änderungen [vorläufig]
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
        elif head == "save" and "to" not in t:  # save WERT as NAME (WERT darf ein Ternär sein: save if ... as NAME)
            a = save_as_index(t)
            if a < 0:
                raise SyntaxError("albus: save braucht 'save WERT as NAME'")
            v = t[1:a]
            value = self.do_if(v, env) if v[:1] == ["if"] else self.expr(v, 0, env)[0]
            for name in t[a + 1:]:  # save WERT as A, B: derselbe Wert für mehrere Namen [vorläufig]
                if name != ",":
                    self.put(name, value, env)
        elif head == "save":  # save X to "datei" | save X to NAME as file | save X to NAME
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
        elif head == "on" and t[1] == "path":  # on path "/x" do FUNC: eine Webseite [vorläufig]
            self.routes[unquote(t[2])] = t[4]
        elif head == "on" and t[1] == "key" and "do" in t:  # on key NAME do FUNC
            self.keymap[t[2]] = (t[4], None) if len(t) == 5 else (" ".join(t[4:]), env)  # ein Name oder eine ganze Zeile
        elif head == "on" and t[1] == "key":  # on key BASIC up count: eine Taste abwarten
            keys = KEYSETS.get(t[2], (t[2],))
            while True:
                if self.read_key() in keys:
                    self.exec_line(" ".join(t[3:]), env)
                    break
        elif head == "expect":
            self.do_expect(t, env)
        elif head == "break":
            if not self.loops:
                raise AlbusError("break gehört in eine Schleife (for each / loop until)")
            raise Break()
        elif head == "init":
            self.do_init(t, env)
        elif head == "add":
            self.do_add(t, env)
        elif head == "loop":
            names = [x for x in t[1:] if x not in ("and", ",")]
            while True:
                for n in names:
                    self.call(n, [])
        elif head == "exec":  # exec NAME [werte...]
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
        elif head == "if":
            return self.do_if(t, env)
        elif head == "delete" and t[1:3] == ["last", "of"]:  # delete last of X [vorläufig]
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
        elif head == "set":  # set TARGET plus VALUE: ändert das echte TARGET (wie add) [vorläufig]
            self.do_add(["add", *t[3:], "to", t[1]], env)
        elif head == "get":  # get NAME as such from FOLDER: Sammlung aller Dateien des Ordners [vorläufig]
            folder, _ = self.expr(t, 5, env)
            self.g[t[1]] = self.read_folder(str(folder))
        elif head in STEPS and head not in self.funcs:  # up/down/mult/div X [N]: X = X + N, - N, * N, / N (ohne N: 1) [vorläufig]
            amount = self.expr(t, 2, env)[0] if len(t) > 2 else 1
            self.put(t[1], self.call(STEPS[head], [self.get(t[1], env), amount]), env)
        else:
            if len(t) > 2 and t[0] in TYPES and t[1] == "from":  # TYPE from X: der Typ wird einmal genannt, nicht geprüft
                t = t[2:]
            return self.expr(t, 0, env)[0]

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

    def enter_screen(self):
        """Eigener Bildschirm (wie nano): nichts landet im Scrollback."""
        if not self.screen:
            os.system("")  # ANSI unter Windows einschalten
            sys.stdout.write("\x1b[?1049h")
            self.screen = True

    def draw(self, text, cur):
        """Zeichnet ohne vorher zu löschen (kein Flackern, kein Springen)."""
        self.enter_screen()
        out = "\x1b[?25l\x1b[H" + text.replace("\n", "\x1b[K\n") + "\x1b[K\x1b[J"
        if cur is not None:
            out += f"\x1b[{cur[0] + 1};{cur[1] + 1}H"
        sys.stdout.write(out + "\x1b[?25h")
        sys.stdout.flush()

    def leave_screen(self):
        if self.screen:
            sys.stdout.write("\x1b[?1049l")
            sys.stdout.flush()
            self.screen = False

    def live(self):
        """Live-Modus: echtes Terminal unter Windows (Taste für Taste)."""
        try:
            import msvcrt  # noqa: F401
        except ImportError:
            return False
        return sys.stdin.isatty()

    def live_input(self):
        """Eine Zeile tippen; der ganze Text wird bei jeder Taste neu gezeichnet."""
        import msvcrt
        cur = self.g.get("cursor", [0, 0])
        buf = ""
        while True:
            cur[1] = len(buf)
            self.draw(self.g.get("total_text", "") + buf, None)
            ch = msvcrt.getwch()
            if ch in ("\r", "\n"):
                return buf
            if ch == "\x08":
                buf = buf[:-1]
                continue
            if ch in ("\x00", "\xe0"):
                name = ARROWS.get(msvcrt.getwch(), "other")
            elif ord(ch) < 32:
                name = "ctrl_" + chr(ord(ch) + 96)
            else:
                buf += ch
                continue
            if name in self.keymap:  # Taste mit Aktion (on key ... do ...)
                act, kenv = self.keymap[name]
                if kenv is None:
                    self.call(act, [])
                else:
                    self.exec_line(act, kenv)

    # ---------- Zahlen, Ordner, Spielwelt (alles [vorläufig]) ----------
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

    def need_world(self):
        if self.world is None:
            raise AlbusError('kein Level geladen (erst: load_level "datei")')
        return self.world

    def load_level(self, path):
        with open(str(path), encoding="utf-8") as f:
            self.world = World(f.read().replace("\r", ""))

    def move(self, dist):
        self.need_world().move(dist)

    def turn(self, degrees):
        self.need_world().angle += degrees

    def want_window(self):
        """Fenster statt ASCII? ALBUS_WINDOW=0 aus, =1 an (auch ohne Terminal, z. B. Tests), sonst an im echten Terminal [vorläufig]."""
        flag = os.environ.get("ALBUS_WINDOW", "")
        if flag == "0":
            return False
        if flag == "" and not self.live() and not self.force_window:
            return False
        try:
            import cubewin  # noqa: F401
        except ImportError:
            return False
        return True

    def open_window(self):
        """open_window: das Spiel läuft in einem echten Fenster (auch wenn kein Terminal da ist) [vorläufig]."""
        self.force_window = True
        if os.environ.get("ALBUS_WINDOW") == "0":
            return  # ausdrücklich ohne Fenster (Tests): ASCII
        if not self.want_window():
            raise AlbusError("kein Fenster möglich (pygame fehlt: pip install pygame)")
        self.window_for(None)

    def window_for(self, world):
        if self.window is None and self.want_window():
            import cubewin
            self.window = cubewin.Window(world, self.g)
        return self.window

    def show_view(self):
        world = self.need_world()
        win = self.window_for(world)
        if win:
            win.show(world, self.g)
            return
        w, h = int(self.g.get("view_width", 40)), int(self.g.get("view_height", 16))
        frame = world.render(w, h)
        if self.live():
            self.draw(frame + "\n", None)
        else:
            print(frame)

    def cell(self, x, y):
        """cell X and Y: 0 = frei, sonst die Wandart der Kachel [vorläufig]."""
        return self.need_world().wall(math.floor(float(x)), math.floor(float(y)))

    def start_frame(self):
        """start_frame: neues Bild beginnen (für draw_column) [vorläufig]."""
        self.frame_cols = []

    def draw_column(self, col, dist, side, kind, hit):
        """draw_column COL and DIST and SIDE and KIND and HIT: eine Wandspalte vormerken [vorläufig]."""
        n = int(self.g.get("view_columns", 80))
        cols = getattr(self, "frame_cols", None)
        if cols is None:
            cols = self.frame_cols = []
        while len(cols) < n:
            cols.append((1e9, 0, 0, 0.0))
        i = int(col)
        if 0 <= i < n:
            cols[i] = (max(float(dist), 0.05), int(side), int(kind), float(hit))

    def show_frame(self):
        """show_frame: das mit draw_column gebaute Bild zeigen (Fenster oder ASCII) [vorläufig]."""
        cols = getattr(self, "frame_cols", None) or []
        win = self.window_for(self.need_world())
        if win:
            win.world = self.need_world()  # fuer die Maus
            win.show_columns(cols, self.g)
            return
        frame = ascii_of(cols, int(self.g.get("view_height", 16)))
        if self.live():
            self.draw(frame + "\n", None)
        else:
            print(frame)

    def play(self, sound):
        """Ton abspielen (nur im echten Terminal unter Windows; sonst still, damit Tests ruhig bleiben)."""
        if self.window and self.window.play(str(sound)):
            return
        if not self.live():
            return
        try:
            import winsound
            winsound.PlaySound(str(sound), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            pass

    def keypress(self):
        """Wartet auf eine Taste, führt ihre `on key`-Aktion aus und liefert den Tastennamen."""
        key = self.read_key()
        if key in self.keymap:
            act, kenv = self.keymap[key]
            if kenv is None:
                self.call(act, [])
            else:
                self.exec_line(act, kenv)
        return key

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

    def call(self, name, args):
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

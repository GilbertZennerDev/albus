"""Werte und Fehler von albus: Text- und Listentypen, Level, Verweise, die Steuer-Exceptions."""
import html
import json
import math
import os

import lang


def relate(a, b):
    """Vergleich als Wort: lt (kleiner), equal (gleich), mt (größer)."""
    try:
        return "lt" if a < b else "mt" if a > b else "equal"
    except TypeError:
        a, b = str(a), str(b)
        return "lt" if a < b else "mt" if a > b else "equal"


class Redirect(Exception):
    """`redirect "/pfad"` in einer Seite: der Browser soll woanders hin (303) [vorläufig]."""
    def __init__(self, location):
        self.location = location


class Break(Exception):
    """`break` in einer Schleife: sie endet sofort [vorläufig]."""


class Quit(Exception):
    pass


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

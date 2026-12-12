"""Terminal, Fenster, Raycasting und Ton: der Teil von albus, der etwas zeigt oder abspielt."""
import math
import os
import sys

from values import AlbusError, World, ascii_of


ARROWS ={"H": "up", "P": "down", "K": "left", "M": "right",
          "G": "home", "O": "end", "S": "delete"}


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



class ScreenMixin:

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

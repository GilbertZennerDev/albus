"""Echtes Fenster fuer den albus-Raycaster: Texturen, Boden/Decke, Tasten, Ton (pygame). [vorlaeufig]
Wird von albus.py erst beim ersten show_view geladen. Ohne pygame bleibt albus beim ASCII-Bild.
Test ohne Bildschirm: ALBUS_WINDOW=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy,
ALBUS_KEYS="w,w,d,q" (Tasten aus der Umgebung statt von der Tastatur), ALBUS_SHOT=datei.png (letztes Bild speichern)."""
import math
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

COLS, ROWS = 320, 200   # Strahlen und Bildhoehe, wird auf SCALE vergroessert
SCALE = 2
MOUSE_SENS = 0.15  # Grad pro Pixel
KEYS = {pygame.K_RETURN: "return", pygame.K_SPACE: "space", pygame.K_UP: "up", pygame.K_DOWN: "down",
        pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_ESCAPE: "esc", pygame.K_HOME: "home",
        pygame.K_END: "end", pygame.K_DELETE: "delete"}
CEILING, FLOOR = (38, 44, 70), (74, 64, 56)


class Window:
    def __init__(self, world, g):
        pygame.init()
        self.script = [k.strip() for k in os.environ.get("ALBUS_KEYS", "").split(",") if k.strip()] \
            if "ALBUS_KEYS" in os.environ else None
        self.screen = pygame.display.set_mode((COLS * SCALE, ROWS * SCALE))
        pygame.display.set_caption("albus cube3d")
        pygame.key.set_repeat(120, 40)  # w gehalten = weiterlaufen
        self.frame = pygame.Surface((COLS, ROWS))
        self.clock = pygame.time.Clock()
        self.textures = {}   # Wandart -> Bild
        self.sounds = {}
        self.audio = None
        self.shot = os.environ.get("ALBUS_SHOT")
        self.world = None
        self.fire, self.t, self.flick, self.last_tick = 0.0, 0.0, 1.0, 0   # Feuer-Effekt, siehe look()
        pygame.mouse.set_visible(False)   # Maus dreht die Kamera, Esc beendet das Spiel
        pygame.event.set_grab(True)
        self.load_textures(g)

    def load_textures(self, g):
        coll = g.get("textures")
        files = sorted(coll.values(), key=lambda a: a.name) if coll else []
        imgs = []
        for a in files:
            try:
                imgs.append(pygame.image.load(a.path).convert())
            except Exception:
                pass
        self.tex_list = imgs

    def texture(self, kind):
        if not self.tex_list:
            return None
        return self.tex_list[(kind - 1) % len(self.tex_list)]

    def show(self, world, g):
        self.world = world
        self.look(g)
        if "textures" in g and not self.tex_list:
            self.load_textures(g)
        self.begin()
        n = COLS
        for c, (dist, side, kind, hit) in enumerate(world.casts(n)):
            self.column(c, n, dist, side, kind, hit)
        self.minimap(world)
        self.present()

    def show_columns(self, cols, g):
        """Bild aus Spalten (dist, side, kind, hit), die albus selbst berechnet hat."""
        self.look(g)
        if "textures" in g and not self.tex_list:
            self.load_textures(g)
        self.begin()
        n = max(1, len(cols))
        for c, (dist, side, kind, hit) in enumerate(cols):
            self.column(c, n, dist, side, kind, hit)
        self.present()

    def look(self, g):
        """Feuer-Stufe aus der albus-Variable `fire` (0 = aus, 1 = alles brennt) und Zeit fuer die Flammen [vorlaeufig]."""
        try:
            self.fire = float(g.get("fire", 0) or 0)
        except (TypeError, ValueError):
            self.fire = 0.0
        self.t = pygame.time.get_ticks() / 1000.0
        self.flick = 1 + 0.12 * math.sin(self.t * 13) + 0.08 * math.sin(self.t * 29 + 1)

    def begin_fire(self):
        """Decke = Rauch, Boden = Glut; beides flackert."""
        f, h, fl = self.frame, ROWS // 2, self.flick
        for y in range(0, h, 2):
            k = y / h
            glow = fl * (0.2 + 0.8 * k * k)
            f.fill((min(255, int(25 + 120 * glow)), int(6 + 30 * glow), int(6 + 8 * glow)), (0, y, COLS, 2))
        for y in range(h, ROWS, 2):
            k = (y - h) / (ROWS - h)
            glow = fl * (1 - 0.7 * k)
            f.fill((min(255, int(35 + 160 * glow)), min(255, int(10 + 50 * glow)), int(4 + 10 * glow)), (0, y, COLS, 2))

    def flames(self, x0, wd, c, top, lh):
        """Zungen aus Feuer am Fuss der Wand: rot ganz hoch, orange darin, gelb im Kern."""
        n = (math.sin(c * 0.9 + self.t * 7) + math.sin(c * 0.37 - self.t * 5) + math.sin(c * 2.1 + self.t * 11) + 3) / 6
        fh = int(lh * (0.15 + 0.5 * n * self.fire))
        bot = min(ROWS, top + lh)
        for i, col in enumerate(((200, 40, 10), (255, 120, 20), (255, 215, 90))):
            hh = int(fh * (1 - i * 0.3))
            if hh > 0:
                self.frame.fill(col, (x0, bot - hh, wd, hh))

    def embers(self):
        """Funken, die aufsteigen."""
        for i in range(48):
            x = (i * 7919 + 9 * math.sin(self.t * 2 + i)) % COLS
            y = ROWS - ((self.t * (18 + (i * 13) % 40) + i * 53) % ROWS)
            col = (255, 200, 60) if i % 3 else (255, 110, 20)
            self.frame.fill(col, (int(x), int(y), 1 + i % 2, 1 + i % 2))

    def begin(self):
        """Neues Bild: Decke und Boden."""
        f = self.frame
        if self.fire:
            self.begin_fire()
            return
        f.fill(CEILING, (0, 0, COLS, ROWS // 2))
        f.fill(FLOOR, (0, ROWS // 2, COLS, ROWS - ROWS // 2))

    def column(self, c, n, dist, side, kind, hit):
        """Eine Wandspalte c von n (n darf kleiner als COLS sein: dann ist die Spalte breiter)."""
        f = self.frame
        x0, x1 = c * COLS // n, (c + 1) * COLS // n
        wd = max(1, x1 - x0)
        lh = int(ROWS / max(dist, 0.05))
        tex = self.texture(kind)
        shade = max(0.25, 1 - dist / 9) * (0.7 if side else 1)
        if tex is None:
            col = pygame.Surface((1, 1))
            col.fill((int(200 * shade),) * 3)
            f.blit(pygame.transform.scale(col, (wd, min(lh, ROWS))), (x0, (ROWS - min(lh, ROWS)) // 2))
            return
        tw, th = tex.get_size()
        tx = min(max(int(hit * tw), 0), tw - 1)
        if lh > ROWS:  # Wand groesser als das Bild: nur den sichtbaren Teil der Textur nehmen
            vis = th * ROWS / lh
            y0 = int((th - vis) / 2)
            src = tex.subsurface((tx, y0, 1, max(1, int(vis))))
            strip = pygame.transform.scale(src, (wd, ROWS))
            top = 0
        else:
            strip = pygame.transform.scale(tex.subsurface((tx, 0, 1, th)), (wd, max(1, lh)))
            top = (ROWS - lh) // 2
        if self.fire:  # Wand glueht orange und flackert, Feuer leckt am Fuss hoch
            d = max(0.35, 1 - dist / 12) * (0.8 if side else 1) * self.flick
            strip.fill((min(255, int(255 * d * 1.2)), int(255 * d * 0.6), int(255 * d * 0.3)), special_flags=pygame.BLEND_MULT)
            f.blit(strip, (x0, top))
            self.flames(x0, wd, c, top, lh)
            return
        if shade < 1:
            d = int(255 * shade)
            strip.fill((d, d, d), special_flags=pygame.BLEND_MULT)
        f.blit(strip, (x0, top))

    def minimap(self, world):
        """Vogelperspektive oben links mit Spur und Auto - nur wenn ein virtuelles Auto fährt (world.trail) [vorlaeufig]."""
        trail = getattr(world, "trail", None)
        if trail is None:
            return
        cell = max(4, min(14, 110 // max(len(world.grid), max(len(r) for r in world.grid))))
        ox = oy = 6
        for r, row in enumerate(world.grid):
            for c in range(len(row)):
                col = (200, 190, 170) if world.wall(c, r) else (30, 30, 40)
                pygame.draw.rect(self.frame, col, (ox + c * cell, oy + r * cell, cell - 1, cell - 1))
        pts = [(ox + x * cell, oy + y * cell) for x, y in trail]
        if len(pts) > 1:
            pygame.draw.lines(self.frame, (90, 200, 255), False, pts, 1)
        a = math.radians(world.angle)
        cx, cy = ox + world.x * cell, oy + world.y * cell
        pygame.draw.circle(self.frame, (255, 80, 60), (int(cx), int(cy)), max(2, cell // 3))
        pygame.draw.line(self.frame, (255, 255, 255), (cx, cy), (cx + math.cos(a) * cell * 0.9, cy + math.sin(a) * cell * 0.9), 2)

    def present(self):
        """Bild auf den Bildschirm."""
        if self.fire:
            self.embers()
        pygame.transform.scale(self.frame, self.screen.get_size(), self.screen)
        pygame.display.flip()
        if self.shot:
            pygame.image.save(self.screen, self.shot)
        pygame.event.pump()

    def read_key(self):
        from values import Quit
        if self.script is not None:  # Tasten aus ALBUS_KEYS, danach Ende
            if not self.script:
                raise Quit()
            key = self.script.pop(0)
            if key.startswith("mouse:"):  # Test: "mouse:40" = Maus 40 Pixel nach rechts
                self.world.angle += float(key[6:]) * MOUSE_SENS
                return "mouse"
            return key
        while True:
            dx = 0
            for e in pygame.event.get():
                if e.type == pygame.MOUSEMOTION:
                    dx += e.rel[0]
                if e.type == pygame.QUIT:
                    raise Quit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_c and e.mod & pygame.KMOD_CTRL:
                        raise Quit()
                    if e.mod & pygame.KMOD_CTRL and pygame.K_a <= e.key <= pygame.K_z:
                        return "ctrl_" + chr(e.key)
                    if e.key in KEYS:
                        return KEYS[e.key]
                    if e.unicode:
                        return e.unicode.lower()
            if dx and self.world:
                self.world.angle += dx * MOUSE_SENS
                return "mouse"  # kein Tasten-Name im keymap: nur neu zeichnen
            now = pygame.time.get_ticks()
            if self.fire and now - self.last_tick >= 90:  # Feuer bewegt sich auch ohne Taste: ca. 11 Bilder/s
                self.last_tick = now
                return "tick"
            self.clock.tick(60)

    def play(self, path):
        """Ton ueber pygame.mixer; False = nicht moeglich (dann versucht albus winsound)."""
        if self.audio is None:
            try:
                pygame.mixer.init()
                self.audio = True
            except Exception:
                self.audio = False
        if not self.audio:
            return False
        try:
            if path not in self.sounds:
                self.sounds[path] = pygame.mixer.Sound(path)
            snd = self.sounds[path]
            if path.endswith("_loop.wav"):  # Name mit _loop.wav = Dauerton, startet nicht doppelt [vorlaeufig]
                if not snd.get_num_channels():
                    snd.play(loops=-1)
            else:
                snd.play()
            return True
        except Exception:
            return False

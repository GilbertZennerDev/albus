r"""Erzeugt die Assets fuer examples\fahrenheit451.alb: drei Texturen (Buecherregal, Ziegel, Fenster) und ein Knistern.
Aufruf (im Ordner albus):  python tools\make_f451_assets.py
Alles wird aus Zufall mit festem Startwert gemalt, also bei jedem Lauf gleich."""
import math
import os
import random
import struct
import wave

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

OUT = os.path.join("examples", "fahrenheit451")
TEX = os.path.join(OUT, "textures")
SND = os.path.join(OUT, "sounds")
rnd = random.Random(451)


def glow_edges(s, amount):
    """Glut: orange Risse und Funken ueber ein fertiges Bild."""
    for _ in range(amount):
        x, y = rnd.randrange(64), rnd.randrange(64)
        for k in range(rnd.randint(2, 7)):
            c = rnd.choice(((255, 140, 30), (255, 90, 10), (255, 210, 80)))
            s.set_at(((x + k) % 64, (y + rnd.randint(-1, 1)) % 64), c)


def books():
    s = pygame.Surface((64, 64))
    s.fill((46, 28, 16))
    for row in range(4):
        y0 = row * 16
        pygame.draw.rect(s, (70, 44, 24), (0, y0 + 14, 64, 2))   # Regalbrett
        x = 1
        while x < 62:
            w = rnd.randint(3, 6)
            h = rnd.randint(9, 13)
            burnt = rnd.random() < 0.35
            col = rnd.choice(((120, 30, 24), (30, 60, 100), (70, 100, 50), (140, 100, 40), (90, 50, 90)))
            if burnt:
                col = tuple(c // 4 for c in col)
            pygame.draw.rect(s, col, (x, y0 + 14 - h, w, h))
            pygame.draw.line(s, (255, 190, 60) if not burnt else (255, 100, 20), (x, y0 + 14 - h), (x + w - 1, y0 + 14 - h))
            x += w + 1
    pygame.draw.rect(s, (24, 14, 8), (0, 0, 2, 64))
    pygame.draw.rect(s, (24, 14, 8), (62, 0, 2, 64))
    glow_edges(s, 40)
    return s


def brick():
    s = pygame.Surface((64, 64))
    s.fill((26, 22, 20))
    for row in range(8):
        off = 8 if row % 2 else 0
        for x in range(-8 + off, 64, 16):
            shade = rnd.randint(34, 62)
            pygame.draw.rect(s, (shade + 8, shade - 6, shade - 12), (x + 1, row * 8 + 1, 14, 6))
    glow_edges(s, 60)
    return s


def window():
    s = pygame.Surface((64, 64))
    for y in range(64):  # von Gelb (oben) nach Rot (unten): dahinter brennt es
        k = y / 63
        pygame.draw.line(s, (255, int(230 - 150 * k), int(100 - 90 * k)), (0, y), (63, y))
    for _ in range(30):
        pygame.draw.circle(s, (255, 240, 160), (rnd.randrange(64), rnd.randrange(64)), rnd.randint(1, 4))
    for x in (0, 31, 62):
        pygame.draw.rect(s, (22, 14, 10), (x, 0, 3, 64))
    for y in (0, 31, 62):
        pygame.draw.rect(s, (22, 14, 10), (0, y, 64, 3))
    return s


def crackle(path, seconds=4, rate=22050):
    """Rauschen (Feuer-Grundton) plus viele kleine Knacker. Anfang und Ende sind leise, damit die Schleife nicht klackt."""
    n = rate * seconds
    data = [0.0] * n
    low = 0.0
    for i in range(n):  # braunes Rauschen = dumpfes Fauchen
        low = low * 0.995 + rnd.uniform(-1, 1) * 0.06
        data[i] = low * 0.9 + rnd.uniform(-1, 1) * 0.03
    for _ in range(seconds * 40):  # Knacker
        p = rnd.randrange(n - 800)
        amp = rnd.uniform(0.2, 0.8)
        for k in range(rnd.randint(60, 700)):
            data[p + k] += rnd.uniform(-1, 1) * amp * math.exp(-k / 80)
    fade = rate // 20
    out = bytearray()
    for i, v in enumerate(data):
        edge = min(1.0, i / fade, (n - 1 - i) / fade)
        out += struct.pack("<h", int(max(-1, min(1, v * edge)) * 20000))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(out))


def main():
    pygame.init()
    os.makedirs(TEX, exist_ok=True)
    os.makedirs(SND, exist_ok=True)
    for name, img in (("1_books.png", books()), ("2_brick.png", brick()), ("3_window.png", window())):
        pygame.image.save(img, os.path.join(TEX, name))
    crackle(os.path.join(SND, "fire_loop.wav"))
    print("fertig:", TEX, SND)


if __name__ == "__main__":
    main()

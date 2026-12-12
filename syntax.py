"""Zeilen von albus lesen: in Wörter zerlegen, Kommentare und Blöcke erkennen."""
import re

from values import AlbusError

TOKEN = re.compile(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\d+[A-Za-z_][A-Za-z_0-9.]*|[A-Za-z_][A-Za-z_0-9.]*|-?\d+(?:\.\d+)?|,|:|\(|\)|\*|/|\+|=')
STEPS = {"up": "plus", "down": "minus", "mult": "times", "div": "over"}  # up n 5, down n 5, mult n 5, div n 5
HEADS = {"write", "save", "cancel", "return", "on", "break", "init", "add", "loop", "exec", "if", "delete", "set", "get",
         "for", "use", "fn", "prog", "test", "expect", "up", "down", "mult", "div", "lest", "do", "chaos", "and"}  # Wörter, mit denen eine Zeile beginnen darf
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


"""Sprachen für albus: eine Datei hat in der ersten Zeile `#lang de` (oder fr) und darf dann deutsche (französische)
Schlüsselwörter benutzen. Vor dem Lauf wird jede Zeile Wort für Wort ins Englische übersetzt, der Kern bleibt englisch.
Eine neue Sprache = eine Datei lang\\XX.json: {"name": "...", "words": {"fremdes wort": "english"}}. [vorläufig]
Texte in Anführungszeichen und Kommentare bleiben unberührt. Umlaute/Akzente dürfen fehlen (fuer = für) und werden in
Namen zu ASCII (größe -> groesse), weil der Kern nur A-Z-Namen kennt."""
import json
import os
import re
import unicodedata

LANG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lang")
PRAGMA = re.compile(r"\s*(?:#|//)\s*lang\s+([A-Za-z-]+)\s*$")
WORD = re.compile(r"\w[\w.]*")
FOLD = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "œ": "oe", "æ": "ae"}
_TABLES = {}


class LangError(Exception):
    pass


def fold(word):
    """Wort in ASCII: ä -> ae, é -> e. Groß/Klein bleibt."""
    word = "".join(FOLD.get(c, c) for c in word)
    return "".join(c for c in unicodedata.normalize("NFKD", word) if not unicodedata.combining(c))


def available():
    if not os.path.isdir(LANG_DIR):
        return ["en"]
    return ["en"] + sorted(f[:-5] for f in os.listdir(LANG_DIR) if f.endswith(".json"))


def table(code):
    """(Wörter, längste Wortfolge) einer Sprache; Schlüssel sind ASCII-klein gefaltet."""
    if code in _TABLES:
        return _TABLES[code]
    path = os.path.join(LANG_DIR, code + ".json")
    if not re.fullmatch(r"[A-Za-z-]+", code) or not os.path.isfile(path):
        raise LangError(f"Sprache '{code}' kenne ich nicht (vorhanden: {', '.join(available())})")
    with open(path, encoding="utf-8") as f:
        words = json.load(f)["words"]
    out = {" ".join(fold(w).lower().split()): v for w, v in words.items()}
    _TABLES[code] = (out, max(len(k.split()) for k in out))
    return _TABLES[code]


ERR_DIR = os.path.join(LANG_DIR, "errors")
_ERRORS = {}
ERR_LANG = "en"  # Sprache der Meldungen = `#lang` der Hauptdatei; ohne Pragma (oder de/en) bleibt es Deutsch [vorläufig]


def set_error_lang(code):
    global ERR_LANG
    ERR_LANG = code


def error_table(code):
    """[(Regex, Übersetzung)] der Fehlermeldungen einer Sprache, längste Vorlage zuerst; leer, wenn es keine Datei gibt."""
    if code in _ERRORS:
        return _ERRORS[code]
    path = os.path.join(ERR_DIR, code + ".json")
    rules = []
    if re.fullmatch(r"[A-Za-z-]+", code) and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for de, local in data["messages"].items():
            rx = re.escape(de)
            rx = re.sub(r"\\\{\d+\\\}", "(.*?)", rx)
            rules.append((len(de), re.compile(rx, re.S), local))
        rules.sort(key=lambda r: -r[0])
        rules = [(rx, local) for _, rx, local in rules]
    _ERRORS[code] = (rules, data["line"] if rules else None)
    return _ERRORS[code]


def localize(msg, code=None):
    """Deutsche Fehlermeldung in die Sprache der Datei übersetzen; was nicht passt, bleibt deutsch."""
    rules, _ = error_table(code or ERR_LANG)
    for rx, local in rules:
        m = rx.fullmatch(msg)
        if m:
            try:
                return local.format(*m.groups())
            except (IndexError, KeyError):
                return msg
    return msg


def localize_where(where, code=None):
    """'Zeile 3 in lib\\x.alb' -> 'Ligne 3 in lib\\x.alb'."""
    _, word = error_table(code or ERR_LANG)
    return re.sub(r"^Zeile ", word + " ", where) if word and where else where


def detect(src):
    """Sprachcode aus der ersten Zeile mit Inhalt (`#lang de`), sonst 'en'."""
    for line in src.splitlines():
        if line.strip():
            m = PRAGMA.match(line)
            return m.group(1).lower() if m else "en"
    return "en"


def translate_code(seg, words, longest):
    """Ein Stück ohne Text und Kommentar: Wörter und Wortfolgen ersetzen, andere Namen nur falten."""
    parts = WORD.split(seg)
    found = WORD.findall(seg)
    out, i = [], 0
    while i < len(found):
        out.append(parts[i])
        for k in range(min(longest, len(found) - i), 0, -1):
            if k > 1 and any(parts[i + j].strip(" ") for j in range(1, k)):
                continue  # Wörter einer Folge nur durch Leerzeichen getrennt
            hit = words.get(" ".join(fold(w).lower() for w in found[i:i + k]))
            if hit is not None:
                out.append(hit)
                i += k
                break
        else:
            out.append(fold(found[i]))
            i += 1
    out.append(parts[len(found)])
    return "".join(out)


def translate_line(raw, code, string_end):
    """Eine (logische) Zeile übersetzen. string_end(s, i) kommt aus albus.py (Ende eines Textes)."""
    if code == "en":
        return raw
    words, longest = table(code)
    out, code_start, i = [], 0, 0
    while i < len(raw):
        c = raw[i]
        if c == '"':
            end = string_end(raw, i)
            if end < 0:
                break
            out.append(translate_code(raw[code_start:i], words, longest))
            out.append(raw[i:end])
            i = code_start = end
        elif c == "#" or raw[i:i + 2] == "//":
            break
        else:
            i += 1
    out.append(translate_code(raw[code_start:i], words, longest))
    out.append(raw[i:])
    return "".join(out)


# ---- Umkehrung: englischer Code -> eigene Sprache (für `--translate` und die Web-App) [vorläufig] ----
# Bei mehreren Wörtern für dasselbe englische Wort gilt das erste in der JSON-Datei, außer hier.
PREFER = {"de": {"return": "gib zurück", "exec": "führe aus", "add": "füge hinzu"}}


def reverse_table(code):
    with open(os.path.join(LANG_DIR, code + ".json"), encoding="utf-8") as f:
        words = json.load(f)["words"]
    rev = {}
    for foreign, en in words.items():
        rev.setdefault(en, foreign)
    rev.update(PREFER.get(code, {}))
    out = {" ".join(k.lower().split()): v for k, v in rev.items()}
    return out, max(len(k.split()) for k in out)


def to_lang(src, code, string_end):
    """Englischen Code in die Sprache `code` übersetzen (Text und Kommentare bleiben), mit `#lang`-Zeile davor."""
    table(code)  # unbekannte Sprache -> LangError
    words, longest = reverse_table(code)
    out = []
    for raw in src.replace("\r\n", "\n").split("\n"):
        pieces, start, i = [], 0, 0
        while i < len(raw):
            c = raw[i]
            if c == '"':
                end = string_end(raw, i)
                if end < 0:
                    break
                pieces += [translate_code(raw[start:i], words, longest), raw[i:end]]
                i = start = end
            elif c == "#" or raw[i:i + 2] == "//":
                break
            else:
                i += 1
        pieces += [translate_code(raw[start:i], words, longest), raw[i:]]
        out.append("".join(pieces))
    return f"#lang {code}\n" + "\n".join(out)


def back(src, code, string_end):
    """Datei mit `#lang`-Zeile zurück ins Englische (ohne die Pragma-Zeile)."""
    return "\n".join(translate_line(ln, code, string_end) for ln in src.split("\n")[1:])


def guess(src):
    """Fehlt `#lang`, aber der Code besteht aus Wörtern einer Sprache: (code, name) der besten, sonst None.
    Mindestens 2 verschiedene Wörter, die es dort gibt und die kein englisches Wort sind. [vorläufig]"""
    if detect(src) != "en":
        return None
    plain = re.sub(r'"(?:[^"\\n]|\.)*"', " ", "\n".join(re.sub(r"(?:#|//).*", "", ln) for ln in src.splitlines()))
    mine = {fold(w).lower() for w in WORD.findall(plain)}
    best = None
    for code in available():
        if code == "en":
            continue
        words, _ = table(code)
        hits = {w for w in mine if w in words and words[w] != w}
        if len(hits) >= 2 and (best is None or len(hits) > best[0]):
            with open(os.path.join(LANG_DIR, code + ".json"), encoding="utf-8") as f:
                best = (len(hits), code, json.load(f).get("name", code))
    return best[1:] if best else None

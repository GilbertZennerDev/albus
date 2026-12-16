"""Liest alle deutschen Fehlermeldungen (AlbusError(...)) aus dem Quelltext und macht daraus Regex-Muster.
Ein {ausdruck} im f-String wird zu (.*). Aufruf: python tools\\extract_errors.py   (gibt die Muster aus)
Wird auch von tests\\test_lang_errors.py benutzt: jedes Muster braucht eine Übersetzung in jeder Sprache. [vorläufig]"""
import ast
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["albus.py", "cli.py", "interpreter.py", "packages.py", "rules.py", "values.py", "syntax.py", "screenmixin.py", "webmixin.py", "web.py", "dbx.py", "pkg.py", "lang.py"]


def pattern_of(node):
    """Vorlage einer String-Konstante oder eines f-Strings: jeder {ausdruck} wird {0}, {1} ...
    Meldungen ohne eigenen Text (nur Platzhalter, z. B. '{a}: {b}') gibt es nicht zurück (None)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        out, n = [], 0
        for v in node.values:
            if isinstance(v, ast.Constant):
                out.append(v.value)
            else:
                out.append("{%d}" % n)
                n += 1
        text = "".join(out)
        return text if len(re.sub(r"\{\d+\}|[\s:.,]", "", text)) >= 6 else None
    return None


def extract():
    found = {}
    for name in FILES:
        path = next((p for p in (os.path.join(ROOT, name), os.path.join(ROOT, "src", name)) if os.path.isfile(p)), None)
        if path is None:
            continue
        tree = ast.parse(open(path, encoding="utf-8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("AlbusError", "LangError") and node.args:
                p = pattern_of(node.args[0])
                if p is not None:
                    found.setdefault(p, f"{name}:{node.lineno}")
    return found


if __name__ == "__main__":
    for p, where in extract().items():
        print(f"{where:16} {p}")

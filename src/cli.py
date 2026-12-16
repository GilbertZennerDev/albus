"""Kommandozeile von albus: Argumente lesen, prüfen/testen/übersetzen/ausführen."""
import json
import re
import sys

import lang
from interpreter import Albus
from syntax import string_end
from values import AlbusError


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


def read_program(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        sys.exit(f"albus: Programmdatei '{path}' gibt es nicht")


def print_report(flags, res, err):
    """Ausgabe von --check / --test: als JSON oder als Text."""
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
    return ok


def check_program(flags, program, path):
    """--check prüft nur, --test führt zusätzlich die test-Blöcke aus. Beendet mit Exit-Code 0 oder 1."""
    a, res, err = Albus(), [], None
    try:
        lines = a.prepare(program, None, path)
        if "--test" in flags:
            res = a.run_tests(lines)
    except AlbusError as e:
        err = e
    sys.exit(0 if print_report(flags, res, err) else 1)


def main(argv):
    if argv[:1] == ["--translate"]:
        return translate_cli(argv[1:])
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or any(f not in ("--check", "--test", "--json") for f in flags):
        sys.exit("Aufruf: python albus.py datei.alb   (oder: --check datei.alb, --test datei.alb)")
    program = read_program(args[0])
    if "--check" in flags or "--test" in flags:
        check_program(flags, program, args[0])
    try:
        Albus().run(program, None, args[0])
    except AlbusError as e:
        sys.exit(str(e))

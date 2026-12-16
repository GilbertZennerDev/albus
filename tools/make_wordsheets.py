"""Wortblatt pro Sprache: erzeugt wordsheets/wortblatt-XX.md aus lang/XX.json (englisches Wort -> Wort in der Sprache).
Aufruf: python tools/make_wordsheets.py [ausgabeordner]   (Standard: Ordner wordsheets neben albus.py) [vorläufig]"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import lang  # noqa: E402


def sheet(code):
    with open(os.path.join(lang.LANG_DIR, code + ".json"), encoding="utf-8") as f:
        data = json.load(f)
    by_en = {}
    for foreign, en in data["words"].items():
        by_en.setdefault(en, []).append(foreign)
    rows = "\n".join(f"| `{en}` | {' / '.join(f'`{w}`' for w in ws)} |" for en, ws in sorted(by_en.items()))
    return (
        f"# albus Wortblatt: {data.get('name', code)}\n\n"
        f"Erste Zeile deiner Datei: `#lang {code}`. Texte in Anführungszeichen und Kommentare bleiben, wie sie sind.\n\n"
        f"| englisch | {data.get('name', code)} |\n| --- | --- |\n{rows}\n"
    )


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "wordsheets")
    os.makedirs(out, exist_ok=True)
    codes = [c for c in lang.available() if c != "en"]
    for code in codes:
        with open(os.path.join(out, f"wortblatt-{code}.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(sheet(code))
    print(f"OK: {len(codes)} Wortblätter in {out}")


if __name__ == "__main__":
    main()

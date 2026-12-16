"""Jede deutsche Kernmeldung braucht eine Übersetzung in jeder lang/errors/XX.json, mit denselben Platzhaltern.
Aufruf: python tests\test_lang_errors.py   (Exit 1 bei Lücken). [vorläufig]"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "src"))
from extract_errors import extract  # noqa: E402
import lang  # noqa: E402

bad = 0
keys = set(extract())
folder = os.path.join(ROOT, "lang", "errors")
for name in sorted(os.listdir(folder)):
    code = name[:-5]
    msgs = json.load(open(os.path.join(folder, name), encoding="utf-8"))["messages"]
    for k in sorted(keys - set(msgs)):
        print(f"{code}: fehlt: {k}")
        bad += 1
    for k in sorted(set(msgs) - keys):
        print(f"{code}: überflüssig (nicht mehr im Kern): {k}")
        bad += 1
    for k, v in msgs.items():
        if sorted(re.findall(r"\{\d+\}", k)) != sorted(re.findall(r"\{\d+\}", v)):
            print(f"{code}: Platzhalter passen nicht: {k}")
            bad += 1
    # Zurück-Probe: jede Vorlage wird erkannt und übersetzt
    for k, v in msgs.items():
        sample = re.sub(r"\{(\d+)\}", lambda m: "v" + m.group(1), k)
        if lang.localize(sample, code) != re.sub(r"\{(\d+)\}", lambda m: "v" + m.group(1), v):
            print(f"{code}: Vorlage wird nicht erkannt: {k}")
            bad += 1
print("Fehlermeldungen: alles übersetzt" if not bad else f"{bad} Probleme")
sys.exit(1 if bad else 0)

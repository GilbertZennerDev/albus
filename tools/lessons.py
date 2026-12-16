# Lektionen der Sandbox. Aufruf: python tools\lessons.py  -> schreibt sandbox.html (aus tools\sandbox.tpl.html)
# und prüft jede Lösung mit albus.py. Erwartete Ausgabe kommt immer von albus.py selbst.
import json
import os
import subprocess
import sys
import tempfile
import shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

L = [
 dict(id="hello", title="Hallo sagen", text=["Mit `write` gibst du Text aus. Text steht in Anführungszeichen, am Ende kommt `to console`."],
      goal="Gib hello aus.", solution='write "hello" to console', gaps=["write", "console"]),
 dict(id="save", title="Merken mit save", text=["`save WERT as NAME` merkt sich einen Wert. Danach nutzt du den Namen wie den Wert.", "Mit `and` hängst du mehrere Dinge in einer Ausgabe aneinander."],
      goal="Merke dir den Namen Anna und begrüße sie.", solution='save "Anna" as name\nwrite "hello" and name to console', gaps=["save", "as", "and"]),
 dict(id="math", title="Rechnen in Wörtern", text=["Rechnen schreibst du wie in der Schule: `2 plus 3`. Mal und geteilt gehen vor: `2 plus 3 times 4` rechnet 2 + (3 · 4) = 14.", "Auch `minus`, `times`, `over` (teilen), `sqrt`, `floor`, `round` gibt es. Die alte Schreibweise `plus 2 and times 3 and 4` geht weiterhin."],
      goal="Rechne 2 plus (3 mal 4).", solution='write 2 plus 3 times 4 to console', gaps=["plus", "times"]),
 dict(id="fn", title="Funktionen", text=["`fn NAME with PARAMETER:` baut eine Funktion. Der Inhalt steht eingerückt darunter. Aufgerufen wird sie mit `exec`, ohne Klammern."],
      goal="Baue greet und rufe sie mit Welt auf.", solution='fn greet with who:\n    write "hello" and who to console\n\nexec greet "Welt"', gaps=["fn", "with", "exec"]),
 dict(id="result", title="Werte zurückgeben", text=["Es gibt kein `return`: die **letzte Zeile** einer Funktion ist ihr Ergebnis. Eine Funktion kann man direkt in einer Ausgabe aufrufen, ohne `exec`. Früher raus willst du? `cancel` (siehe Ternär)."],
      goal="Verdopple 21.", solution='fn double with x:\n    times x and 2\n\nwrite double 21 to console', gaps=["double", "times"]),
 dict(id="ternary", title="Ternär und cancel", text=["`if` ist auch ein Wert: der Zweig, der stimmt, ist das Ergebnis, als letzte Zeile einer Funktion oder hinter `save ... as`. Ein Zweig darf auch `cancel` sein: die Funktion hört sofort auf (`cancel WERT` gibt dabei einen Wert mit)."],
      goal="Sage, ob eine Zahl negativ ist.", solution='fn sign with n:\n    if n lt 0 "minus" lest chaos "plus"\n\nwrite sign -3 to console\nsave if 1 lt 2 "ja" lest chaos "nein" as w\nwrite w to console', gaps=["lt", "lest", "as"]),
 dict(id="steps", title="Hoch, runter, mal, geteilt", text=["`up n 5` rechnet n + 5, `down n 5` n - 5, `mult n 5` n · 5, `div n 5` n : 5. `up n` und `down n` ohne Zahl ändern um 1."],
      goal="Starte bei 10, addiere 5, nimm mal 2.", solution='save 10 as n\nup n 5\nmult n 2\nwrite n to console', gaps=["up", "mult", "write"]),
 dict(id="if", title="Entscheiden mit if", text=["`if A lt B write ...` führt die Aktion nur aus, wenn es stimmt. `lt` heißt kleiner, `mt` größer. Dahinter steht gleich die Aktion (ein optionales `do` davor geht auch). Mit `lest` kommt die nächste Möglichkeit, `lest chaos` heißt: sonst."],
      goal="Sage, ob 3 kleiner als 2 ist.", solution='if 3 lt 2 write "kleiner" to console lest chaos write "nicht kleiner" to console', gaps=["lt", "write", "chaos"]),
 dict(id="loop", title="Zählen und wiederholen", text=["`init counter n` macht einen Zähler bei 0. `up n` zählt eins hoch. `loop until n equals 3:` wiederholt den eingerückten Block, bis die Bedingung stimmt. Schleifen stehen in einer Funktion."],
      goal="Zähle 1, 2, 3.", solution='fn count_up with limit:\n    init counter n\n    loop until n equals limit:\n        up n\n        write n to console\n\nexec count_up 3', gaps=["counter", "until", "up"]),
 dict(id="input", title="Eingabe lesen", text=["`cinput` liest eine Zeile Eingabe. Hier bekommt dein Programm die Zeile unten als Eingabe."],
      goal="Lies einen Namen und begrüße ihn.", stdin="Anna", solution='save cinput as name\nwrite "hello" and name to console', gaps=["cinput", "name"]),
 dict(id="bigdata", title="Listen: thing", text=["`init thing d` macht eine Liste (ein Objekt für alles). `add 5 to d` hängt an, `item 0 of d` liest (Zählung ab 0), `size of d` sagt die Länge."],
      goal="Füge 5 und 7 hinzu, zeige das zweite (item 1) und die Länge.", solution='init thing d\nadd 5 to d\nadd 7 to d\nwrite item 1 of d to console\nwrite size of d to console', gaps=["thing", "item", "size"]),
 dict(id="assets", title="Ordner laden", text=["`use assets` lädt die Bibliothek, `load_models \"ordner\"` liest alle Dateien eines Ordners in die Sammlung `3dmodels`. Zugriff über den Dateinamen: `3dmodels.hero.blend`. Dasselbe gibt es für `textures`, `sounds` und `levels`."],
      goal="Lade die Modelle und zeige, was drin ist.", solution='use assets\nload_models "examples/cube3d/models"\nwrite 3dmodels to console\nwrite 3dmodels.hero.blend to console', gaps=["use", "load_models", "3dmodels"]),
]


def albus(src, stdin):
    d = tempfile.mkdtemp()
    try:
        shutil.copytree(os.path.join(ROOT, "examples"), os.path.join(d, "examples"))
        open(os.path.join(d, "t.alb"), "w", encoding="utf-8", newline="\n").write(src + "\n")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "albus.py"), "t.alb"], cwd=d, input=(stdin or ""), capture_output=True,
                           text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
        return r.stdout.replace("\r\n", "\n").strip("\n"), r.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)


bad = 0
for lesson in L:
    out, err = albus(lesson["solution"], lesson.get("stdin"))
    if err.strip():
        bad += 1
        print("FEHLER", lesson["id"], err)
    lesson["expected"] = out
    for g in lesson["gaps"]:
        assert g in lesson["solution"], (lesson["id"], g)
if bad:
    sys.exit(1)
if "--json" in sys.argv:
    json.dump(L, sys.stdout, ensure_ascii=False)
    sys.exit(0)
tpl = open(os.path.join(ROOT, "tools", "sandbox.tpl.html"), encoding="utf-8").read()
data = json.dumps(L, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
open(os.path.join(ROOT, "sandbox.html"), "w", encoding="utf-8", newline="\n").write(tpl.replace("__LESSONS__", data))
print("ok:", len(L), "Lektionen -> sandbox.html")

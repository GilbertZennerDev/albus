# albus – Roadmap

Grundsatz: erst **laufen lassen**, dann schneller machen. Jede Stufe endet mit einem Programm, das läuft.

## Stufe 1 – Interpreter in Python (FERTIG 2026-11-28)
- `albus.py` liest eine `.alb`-Datei und führt sie direkt aus.
- Läuft: `fn ... with`, Aufruf ohne Klammern, Verschachtelung, `write ... to console`,
  `return [buffer from]`, `save VALUE as NAME`, `load`, `#`-Kommentare.
- Test: `python albus.py examples\hello.alb`, `examples\load.alb`

## Stufe 2 – Texteditor läuft (FERTIG 2026-11-28)
Neu: `prog`, `init text X`, `as such`, `lest be`, `loop A and B`, `exec`, `cinput`, `bigtext`.
Test: `"hallo","welt","exit" | python albus.py examples\texteditor.alb`
Hinweis: `add` an einen text hängt eine neue Zeile an (vorläufige Regel).

## Stufe 2b – Standardbibliothek (FERTIG 2026-11-28)
`use NAME` lädt `lib\NAME.alb`. Bibliothek: cursor, keys, files, editor.
`on key ctrl_o do save_file`, `save X to "datei"`. Der Texteditor besteht jetzt nur noch aus `use editor` + `exec run`.
Noch offen: Pfeiltasten bewegen den Cursor (Tasten sind benennbar, Aktionen fehlen), `add`/`compare`/`if` aus albus selbst.

## Stufe 2c – Gilberts eigene Programme (FERTIG 2026-11-28)
`hello_name`, `notiz`, `counter`, `yes_no` laufen. Neu: `up`, `counter`, `loop until ... equals ...:`,
`on key BASIC ...`, `save X to NAME [as file]`, `write ... and ...`, `lest chaos`, `exec NAME "wert"`, `//`, Bibliothek `yesno`.
Danach: `compare`, `if ... lest ...`, `first/last/line of`, `delete last of`, `random`, `number`; Programme `shopping`, `guess`.
Noch offen: `add` in albus selbst, `bigdata`, Pfeiltasten bewegen den Cursor.

## Stufe 2d – cube3d-Bibliothek (FERTIG 2026-12-03, vorläufig)
Neu: Zahlen-Wörter, `bigdata`, `get ... as such from`, `lib\assets.alb`, `lib\cube3d.alb`, ASCII-Raycaster, `examples\cube3d.alb`.
Fenster mit echten Texturen, Tasten und Ton (pygame, `cubewin.py`) FERTIG 2026-12-03. Offen: Türen/Gegner, Minimap, Mausdrehen, .blend-Modelle zeichnen. Die Lern-Sandbox ist `sandbox.html`.

## Stufe 2e – Webserver (FERTIG 2026-12-04, vorläufig)
`serve`, `on path`, `webpage`, `param`, `redirect`, `share` (web.py). Offen: HTTPS.

## Stufe 2f – Sprache und Web Teil 2 (FERTIG 2026-12-04, vorläufig)
Texte mit `"` und `"""`, `fill`, `for each`/`break`, `save … to line N of`, `use "datei.alb"`, Fehler immer mit Zeilennummer, Pfade `/user/:id`, `record`/`list`/JSON, Cookies und Sitzungen. Sandbox spiegelt Texte, `fill`, `for each`, `break`, `line N of` (Web, `use "datei"`, JSON nicht). Offen: POST-JSON-Body lesen, Sitzungen nur im Speicher, `load`/`save` erkennen `.json` nicht selbst. Der echte Syntaxbaum bleibt Stufe 3.

## Stufe 3 – Echter Parser
- Statt Zeilen-Tricks: Tokenizer -> Syntaxbaum (AST) -> Auswertung.
- Fehlermeldungen mit Zeilennummer, in klarem Deutsch/Englisch.
- Grammatik in `GRAMMATIK.md` festschreiben.

## Stufe 4 – Typen und Sicherheit (das "implizite")
- Typen erkennen statt deklarieren (text, buffer, zahl, liste, ja/nein).
- Sicherheitschecks vor dem Start: unbekannter Name, falscher Typ, fehlende Datei.
- `load` erkennt Dateiart (.txt/.json/...).

## Stufe 5 – Kompilieren (SEHR VIEL SPÄTER, entschieden 2026-11-29)
Wir bleiben vorerst beim Interpreter `albus.py`. Kompilieren erst, wenn die Sprache eingefroren ist
(Grammatik fest, keine `[provisional]`-Regeln mehr, Stufe 3 und 4 fertig, Tests mit Soll-Ausgaben).
Der Python-Interpreter bleibt dann als Referenz. Zwei Wege, einer nach dem anderen:
1. **Bytecode + kleine VM** (in Python): schneller, noch einfach.
2. **albus -> Rust -> .exe**: albus-Code wird in Rust-Code übersetzt, `rustc` baut die .exe.
   Weg 2 ist der einfachste "echte" Compiler, weil Rust die schwere Arbeit macht.
   Alternativ später LLVM direkt.

## Stufe 6 – Selbst bauen (noch später)
Interpreter/Compiler in Rust neu schreiben, später albus in albus (Self-Hosting).

## Offene Entscheidungen
Groß/Klein-Regel (`Prog` vs `fn`), Module/Imports, Rust-Anteil (Ownership?), Zielgruppe.

Stufe 2g: Fernsteuerung `connect`/`send`/`wait`/`disconnect` (WLAN-TCP getestet gegen Fake-Server, Kabel mit pyserial ungetestet), `lib\car.alb`, `examples\car\` (Sketch + Fahrprogramm). Echtes Auto noch nicht gebaut.

Messung 2026-12-04 (`bench\ERGEBNIS.md`): ca. 80 000 Schleifenrunden/s in Python. Regex ist nur ~15 % der Zeit, der Rest ist Zeile-für-Zeile-Auswerten. Reihenfolge: Syntaxbaum (Stufe 3) in Python, neu messen, dann C-Kern als zweite Fassung (Ziel: ESP32/ohne Python).
- Stufe 3a erledigt (Token-Cache): loop 2,45 -> 0,92 s, calls 1,91 -> 1,17 s, text 0,57 -> 0,23 s. Siehe bench\ERGEBNIS.md
- Entscheidung 2026-12-04 (Gilbert): albus bleibt bei Python mit Token-Cache. Kein Syntaxbaum, kein C/C++-Kern vorerst.

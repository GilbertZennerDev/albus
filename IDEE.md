# albus – Programmiersprache (Idee, Stand 2026-11-28)

Diktiert von Gilbert. Das ist der Anfang einer ernsthaften Entwicklung.

## Kern
- Name: **albus**
- Python-Stil, High-Level, imperativ
- Mix aus Python, Rust und gesundem Menschenverstand
- **Zielgruppe (von Gilbert, 2026-12-04):** Programmierer, die weise genug sind, nicht ihre Klugheit beweisen zu wollen. Kein Code, nur um zu zeigen, dass man schlau ist: einfach die Arbeit erledigen.
- **Aufgabe (von Gilbert, 2026-12-04):** ein besseres Python: hyper-imperativ. Man sagt nur, was man will, indem man Module aufruft, und bekommt es, Punkt. Außerdem ein Mix aus Python und Docker: das Rezept aufschreiben, fertig.
- **Grundlage von albus ist der reine gesunde Menschenverstand (wichtig, von Gilbert, 2026-12-04).** Bei jeder unklaren Entscheidung gilt, was ein vernünftiger Mensch ohne Handbuch erwartet.
- Viel **implizites Coding** (für alles, was sowieso immer gleich ist)
- Ursprüngliche Idee: eine **Plain-English-Programmiersprache**

## Beispiele (Originalwortlaut)

### load_file
```
#load_file
#def
fn load_file with fname:
    buffer from load fname
#use
save load_file level.txt as level
```

### say_text
```
#say_text
fn say_text with text:
    write text to console

say_text "bla"
```

### texteditor
```
#texteditor

Prog albus_texteditor:
    Init text total_text
    Init text exit as such as exit()
    fn r_cinput:
        text from cinput
    fn a_cinput:
        add r_cinput to total_text lest be exit
    fn show_total_text:
        write bigtext total_text to console
    fn run:
        loop a_cinput and show_total_text
    Exec run
```

## Entscheidungen (Runde 1, Gilbert)
- Parameter: `with a and b` und `with a, b` beide erlaubt.
- Dateinamen/Texte immer in Anführungszeichen: `load_file "level.txt"`.
- Verschachtelung ohne Klammern: `say_text load_file "level.txt"` (Aufruf greift das Argument rechts).
- `load` = eingebaute "intelligente" Funktion; `buffer` = Datentyp.
- `save VALUE as NAME` ist albus' Schreibweise für `NAME = VALUE` (legt NAME an, Typ implizit). Seit 2026-12-05 (Gilbert): `save 5 as x`, die alte Form ist entfernt.
- Implizit so viel wie möglich: Datentypen, Funktionen, Sicherheitschecks.
- `text` ist ein Datentyp (`Init text total_text`).
- **`as such`**: der Name wird direkt zum Inhalt (`exit` -> "exit"), spart `bla = "bla"`.
  `as exit()`: das Stichwort `exit` ruft später die bekannte Funktion `exit()` auf.
- `lest be X` = "außer der Wert ist X" (`unless value == "X"`). Bewusst gewählt, weil es cool klingt.
- `loop` läuft endlos; `lest be exit` beendet die Eingabe-Schleife.
- `Exec run` ruft eine Funktion auf (Geschmackssache).
- `bigtext` = Stichwort, das "zeilenweise ausgeben" ersetzt.
- `#...` = Kommentare (`#def`, `#use` sind nur Beschriftungen).

## Entscheidungen (Runde 2, Gilbert)
- `lest be exit` heißt `if text != "exit"`; sonst ruft albus implizit `exit()` (wegen `as such as exit()` oben).
- `init text NAME as such` -> NAME bekommt den Inhalt "NAME".
- `load` ist ein Framework mit vielen versteckten Funktionen und Checks.
- **Kernprinzip: nie etwas Klares doppelt schreiben.** Das dämliche `if () exit` wird einmal im Kern
  definiert und kommt nie im Programm vor.
- `from` ist nur eine andere Schreibweise für `=`.
- `add X to Y` ist eine clevere Funktion (liest X ein, fügt es zu Y hinzu). Vieles ist noch undefiniert.
- Alles **klein geschrieben** (`prog`, `init`, `exec`).
- Interpreter zuerst.
- Verschachtelung mit mehreren Argumenten: bewusst offen, einfach halten.

## Entscheidungen (Runde 3, Gilbert – Konzepte)
- **add** wird in albus selbst definiert: `fn add value target:` / `set target plus value`.
  Wichtig: die Funktion ändert den **echten Wert** von `target` (kein Kopie), z. B. `add 1 to counter`.
- **Listen:** `bigtext` = Typ "Array aus Zeilen"; `bigdata` = Array aus Zahlen.
- **compare:** `fn compare a and b:` mit `return a less than b`, `return a equal to b`, `return a more than b`.
- **if:** `if a lt b X lest a equal b Y lest a mt b Z` (ein `do` danach ist optional); `lt` = less than, `mt` = more than.
  (`lst` vermutlich Tippfehler für `lest`.)

## Entscheidungen (Runde 4, Gilbert – eigene Programme)
Entwürfe von Gilbert: `examples\hello_name.alb`, `notiz.alb`, `counter.alb`, `yes_no.alb` (alle laufen).
- **cinput** ist implizit: der Aufruf allein definiert es, kein `init console_input cinput`.
- **lest** heißt überall "sonst" (`add ... lest be`, `if ... lest ...`, `write ... lest chaos`).
- **up X** ist Kurzform für +1 (kein Tippfehler-Risiko mit `add 1 to X`).
- **buffer** ist der allgemeine Eingabe-Platzhalter, braucht kein `init`.
- **save X to NAME** setzt eine Variable; mit `as file` (oder Dateiname in Anführungszeichen) schreibt es eine Datei.
- **`as file as md`**: hängt die Endung an (`"notiz"` -> `notiz.md`), nicht doppelt, wenn sie schon dran ist.
- **and** in `write` fügt ein Leerzeichen zwischen zwei Werten ein.
- **counter** ist ein Typ, startet bei 0. `loop until X equals Y:` ist eine Schleife mit Ende.
- **on key BASIC up count**: wartet auf eine Taste aus BASIC (return, space, Pfeile) und führt dann die Aktion aus.
- **Vorläufig (ich, nicht Gilbert):** Texte heißen Vorsilbe+Antwort (`ConfirmYes`/`ConfirmNo`/`ConfirmChaos`) und
  `write ConfirmYes lest buffer be No lest chaos` wählt nach der Antwort; ohne `chaos` passiert bei fremder Antwort nichts.
  `exec NAME "wert"` gibt Werte mit. `//` ist auch ein Kommentar.
- **Gebaut aus Runde 3:** `compare` (lt/equal/mt) und `if ... do ... lest ... lest chaos do ...` laufen im Kern.
  `add` läuft ebenfalls im Kern (auch für Zahlen); die Version in albus selbst (`set target plus value`) ist noch offen.
- **Vorläufig (ich):** `first/last/line N of X`, `delete last of X`, `random A and B`, `number X` (Unsinn = 0).
- **Neue Programme:** `examples\shopping.alb` (Einkaufsliste, ctrl_d löscht die letzte Zeile), `examples\guess.alb`
  (Zahlenraten; Test mit festem Zufall: `ALBUS_SEED=7`).

## Entscheidungen (Runde 5, cube3d-Bibliothek – alles vorläufig, von mir)
Gilberts Wunsch: Raycasting, Kamera, Bewegung, Texturen, Sounds, Levels; kein Speicher-Management; `load_models "models"` füllt `3dmodels`.
- **Müllabfuhr:** Sprachregel „nie Speicher freigeben“ (macht Python im Interpreter).
- **Import:** `use NAME` bleibt das einzige Import-Wort (`use: load_models "models"` verstehe ich als Aufruf-Beispiel).
- **Ordner-Lader:** `get NAME as such from FOLDER` im Kern; `load_models/textures/sounds/levels` sind 2-Zeilen-Funktionen in `lib\assets.alb`.
  Zugriff über den lokalen Dateinamen: `3dmodels.hero.blend`. Gemerkt werden nur Pfad+Art (.blend wird nicht gelesen).
- **Namen mit Ziffer vorn** (`3dmodels`) sind ein Name; sonst wäre es `3` + `dmodels`.
- **Rechnen** als Präfixwörter (`plus`, `minus`, `times`, `over`, `sqrt`, `floor`, `round`, `sin`, `cos`; Winkel in Grad), dazu negative Zahlen.
- **bigdata** fertig: `init bigdata`, `add N to D`, `item N of D` (ab 1), `save N to item I of D`, `size of X`. `set X plus Y` = `add Y to X`.
  Eine `lib\add.alb` gibt es nicht; `add` bleibt im Kern.
- **Raycaster** (Python, schnell): `load_level`, `move`, `turn`, `show_view` (ASCII), `keypress`, `play`, `player_x/y/angle`.
  Level im cub3d-Stil: `1`-`9` Wand, `0` Boden, `N/E/S/W` Start. Texturen sind geladen, der ASCII-Blick nutzt aber nur die Wandart (1-4 = Zeichensatz).
- **Fenster (Runde 5b, ich, vorläufig):** Gilbert wollte kein ASCII, sondern ein echtes Level mit Texturen. Im echten Terminal öffnet `show_view` jetzt ein pygame-Fenster (`cubewin.py`): Texturen pro Wandart (1 = erste Textur, 2 = zweite ...), Boden/Decke, Tiefen-Schatten, Tasten aus dem Fenster (esc, Fenster zu = Ende), Ton über pygame.mixer. ASCII bleibt nur ohne Terminal (Tests/Pipes). `open_window` (neues Wort, vorläufig) erzwingt das Fenster, `ALBUS_WINDOW=0` erzwingt ASCII. `.alb`-Programm unverändert.
- **Raycasting in reinem albus (Runde 5c, ich, vorläufig, 2026-12-03):** Gilbert wollte sehen, wie der Strahl-Algorithmus in albus selbst aussieht. `lib\raycast.alb` enthält ihn (DDA: Strahl pro Spalte, Kachel für Kachel bis zur Wand, Abstand, Textur-Stelle). Vier neue Bausteine, alle vorläufig: `cell X and Y` (Karte lesen), `start_frame`, `draw_column COL and DIST and SIDE and KIND and HIT`, `show_frame`. Eine eigene `fn show_view` ersetzt das eingebaute. Ergebnis ist Zeichen für Zeichen gleich wie der Python-Raycaster. Preis: ca. 19 Bilder/s bei 160 Spalten (Python: ein Vielfaches).
- **Fahrenheit 451, das ganze Level brennt (Runde 5d, ich, vorläufig, 2026-12-04):** Gilbert wollte eine Hommage. `examples\fahrenheit451.alb` + `examples\fahrenheit451\` (Karte 22x11, Bücherregale/Ziegel/Fenster, Knistern). Drei vorläufige Neuerungen: die Variable `fire` (0..1, im Fenster), Tonnamen `*_loop.wav` (Dauerton) und die Taste `tick` (Fenster schickt sie bei Feuer alle ~90 ms, damit die Flammen ohne Eingabe flackern). Assets malt `tools\make_f451_assets.py`. Das Fenster kennt die Welt jetzt auch bei `use raycast` (Maus dreht dort).
- **Offen:** Türen/Gegner, Minimap, Maus, `.blend`-Modelle zeichnen (pygame kann sie nicht lesen), andere Tonformate als WAV.

## Runde 6, ft_lex-Bonus „Albus als Zielsprache“ (alles vorläufig, von mir, 2026-12-03)
Anlass: `ft_lex --lang=albus` (C:\Dev\42Projects\finished_projects\ft_lex, Bonus V.1 Polyglotism) erzeugt `lex.yy.alb`.
Albus konnte keine Bytes lesen und kein Zeichen einzeln ansehen. Kleinste Erweiterung:
- **Vier Wörter [provisional]:** `read_stdin` (alle Eingabe-Bytes als bigdata), `numbers_of "1 2 3"` (Text zu bigdata),
  `text_of D and A and B` (Bytes A..B ab 1 als Text) und `put X` (Ausgabe ohne Zeilenumbruch).
  Bytes laufen mit surrogateescape durch, damit nichts verändert wird.
- **`lib\lexer.alb` [provisional]:** die eine Scan-Engine (längster Treffer, Gleichstand, `^`, `$`, Trailing Context, Zeilenzählen),
  geschrieben nur in Albus. Der erzeugte Scanner liefert nur Tabellen und `fn yy_rule_N`. `begin NAME` wechselt die Start-Bedingung.
- Albus hat kein `break`: Schleifen enden über Flaggen (`yy_stop`) oder indem man den Zähler ans Ende setzt.
- Tests: `ft_lex\tests\run_bonus_polyglot_albus_tests.ps1` (15 Szenarien).
- Offen: `read_stdin` in der Sandbox (nur das stdin-Feld), Geschwindigkeit (Albus ist ein Zeilen-Interpreter: große Eingaben sind langsam).

## Runde 7, Webserver (alles vorläufig, von mir, 2026-12-04)
Anlass: „anyone wants a webapp these days“. Neue Wörter [provisional]: `serve`, `on path "/x" do FUNC`, `webpage`, `join`, `param`, `request_path`, `request_method`, `redirect`, `share`; optional `fn not_found`.
- Keine Klammern, kein Routing-Framework: ein Pfad = eine Funktion; die Parameter der Funktion werden aus Adresse/Formular gefüllt (wie beim impliziten Parameter aus Globals).
- Sicher von Anfang an: `param` gibt immer HTML-sicheren Text; `redirect` nur zu eigenen Pfaden; `share` nie außerhalb des Ordners; Fehler in einer Seite = 500, Server läuft weiter; Formulare max. 64 KB.
- Socket-Teil in `web.py` (nur bei `serve` geladen). Beispiele: `examples\hello_web.alb`, `examples\guestbook.alb`. Echter Socket-Test: `tests\web-socket-test.ps1`.
- Web-Apps ohne HTML im Programm (2026-12-07, [provisional]): erst als Kernwort `webapp` versucht, wieder entfernt. Richtig ist: albus macht es wie NPM. Paketsystem (`use` sucht `albus_packages`, `pkg.py`, Registry, `albus.lock`), darauf `theme-whatsit`, `ui`, `auth`, `i18n` als reine albus-Pakete; im Kern nur Grundbausteine (`Safe`, `own_path`, SQLite `sql_*`, Passwort-Hash). Beispiele: `examples\sights_web.alb`, `notes_web.alb`. Lücken: keine Namensräume, Registry nur lokal, Fraunces/Inter nicht eingebettet.
- Lücken: nur eine Anfrage gleichzeitig im Interpreter, nicht in der Sandbox, kein HTTPS. (Strings mit `"` und Pfade wie `/user/5` kamen in Runde 8.)

## Runde 8, Sprache und Web Teil 2 (alles vorläufig, von mir, 2026-12-04)
Anlass: Review des Katalogs, „implement 1-5“. Reihenfolge 1, 2, 5, 3, 4.
- Strings: `\"`, `\\`, `\n`; `"""` über mehrere Zeilen (Einrückung wird entfernt); `fill` ersetzt `{name}` (HTML-sicher) und `{!name}` (roh), andere Klammern (CSS) bleiben.
- `for each NAME in WERT:` und `break` (nur in der eigenen Funktion); `save X to line N of TEXT`.
- `use "datei.alb"` relativ zur benutzenden Datei, jede Datei einmal, Fehler nennen die Datei.
- Fehler: jede Meldung hat `Zeile N`, kein Python-Traceback (nur Tests dazu, der Code war schon so).
- Web: `/user/:id` (genaue Pfade gewinnen, Pfadwert schlägt `?id=`), `record`/`list`/`field`, `json_of`/`json_from` (statt `.json`-Erkennung in `load`/`save`, bewusst klein), Sitzungen (`albus_sid`, HttpOnly, SameSite=Lax, im Speicher, max. 1000) und Cookies.
- Lücken: POST-JSON-Body wird nicht gelesen, kein HTTPS, Sitzungen weg beim Neustart.
- Das Arduino-Auto („run/steer with albus“) ist nur eine Idee in `App-Ideen\ideas.md`, noch kein Code.

## Offene Fragen
Module/Imports, Rust-Anteil. (Zielgruppe ist entschieden, siehe „Kern“.) Details nur, wenn ein Programm sie braucht.

## 2026-12-05 Entscheidungen (Gilbert)
- **Kein `return` mehr.** Ergebnis = letzte Zeile der Funktion. Mehrere Fälle = Ternär (`if A lt B X lest chaos Y` ist ein Wert, auch `save if ... as V`).
- **`cancel [WERT]`** ersetzt den frühen Ausstieg: auch als Ternär-Zweig möglich ("aus einem Ternär kann man nicht aussteigen" gilt für albus nicht).
- **`up/down/mult/div X [N]`**. 
- Offen: Ternär mitten in einem Ausdruck (`write if ...`), geschachtelte Ternäre (`lest` ist schon belegt).
- **`for N:`** läuft den Block N-mal (`for limit:`), [provisional]. `break` geht darin, N=0 = kein Lauf, Text = Fehler.
- **`return [WERT]` ist wieder da** (gleich wie `cancel`): WERT darf ein Ternär sein, dessen Zweige auch `cancel` sein dürfen. Letzte Zeile als Ergebnis geht weiter.
- **Referenzen wie C++, keine Pointer:** `fn swap with ref a, ref b:`; beim Aufruf muss eine Variable stehen. Speicher: alles automatisch aufgeräumt (Python-GC); eine Referenz lebt nur während des Aufrufs, also nie hängend. [provisional] Sandbox spiegelt `ref` noch nicht.
- **Kurzformen (2026-12-09), alle [provisional]:** `elif`/`default`/`be` in `if`, Folgezweige übernehmen `a be`; Inline-`fn` und `fn`-lose Definition (`mult with a and x: a*x`); Spezialisierung (`mult3 with x: a = 3`, Basis = Funktion mit passender Parametermenge); `NAME = WERT`; `* / +` als Zeichen; `as such as name: "Text"` (lesen mit `field name of X`); `exec` entfällt bei Funktionsaufrufen; Suffix `xN` wiederholt eine Zeile, `xN and start with V` zählt den ersten freien Namen ab V. Sandbox spiegelt das noch nicht.


## Ein Objekt: thing (2026-12-09)
Fest (Gilbert): alles Zusammengesetzte ist EIN Objekt `thing` mit den Fächern `items` (ab 0), `fields`, `value`; bigdata/list/record sind nur noch Namen dafür; bigtext fällt als eigener Typ weg (Zeilen = items eines Texts). `item` und `line` zählen ab 0. Vorläufig: `value of X`/`items of X`/`fields of X`/`formats of X`, text/buffer/counter/cursor bleiben leichte Grundwerte (Safe bleibt wegen der HTML-Sicherheit eigener Text). lib\lexer.alb rechnet intern `minus ... and 1`, weil die erzeugten Tabellen ab 1 liegen.

## Sprachen (2026-12-11)
- **Albus in der eigenen Sprache (Gilbert):** albus ist einfaches Englisch, also reichen Synonyme für die wenigen Wörter. Erste Zeile `#lang de` / `#lang fr`; `lang.py` übersetzt jede Zeile vor dem Lauf ins Englische (Texte und Kommentare bleiben), Wortlisten in `lang\*.json`, Umlaute dürfen als ae/oe/ue fehlen, Namen werden ASCII. Heute: en, de, fr, es, pt. [vorläufig]
- **Nächste Sprachen nach Markt:** Spanisch und Portugiesisch sind seit 2026-12-11 drin; später Hindi, Chinesisch, Japanisch, Russisch, Arabisch (brauchen Nicht-ASCII-Namen im Kern). Lëtzebuergesch bleibt draußen.
- **Offen:** Variable heißt wie ein übersetztes Wort (Kollisionsschutz), Sandbox-Mirror (Lern-Tab) kennt `#lang` noch nicht.

# albus – Katalog aller Funktionen (Stand 2026-12-09)

Quelle: CLAUDE.md (Regeln), IDEE.md (Entscheidungen), ROADMAP.md, albus.py, lib\, Pakete.
Status: **fest** = Gilbert hat es entschieden · **vorl.** = vorläufig (Platzhalter von mir) · **fehlt** = gibt es nicht · **Sandbox** = steht auch im JS-Lern-Interpreter.

## 1. Grundlagen der Sprache
| Funktion | Syntax | Status |
|---|---|---|
| Programmblock | `prog NAME:` | fest |
| Einrückung, Blöcke | 4 Leerzeichen, Kopfzeile endet mit `:` | fest |
| Kommentare | `#`, `//` | fest / vorl. |
| Kleinschreibung, Wörter statt Zeichen | alles lowercase | fest |
| Texte | `"..."`, `\"` `\\` `\n`, mehrzeilig `"""` | vorl. |
| Zahlen, negative Zahlen | `5`, `-0.25` | vorl. |
| Namen mit Ziffer am Anfang | `3dmodels` | vorl. |
| „Meintest du …?" bei Tippfehlern | difflib 0.75 | vorl. |
| Fehler mit Zeilennummer | `Zeile N`, bei `use "datei"` mit Dateiname | fest |
| Mehrere Befehle in einer Zeile | `a then b` | vorl. |
| Zeile wiederholen | `LINE xN`, `xN and start with V` | vorl. (neu) |
| Aufruf ohne `exec` | `move "east"` | vorl. (neu) |

## 2. Variablen und Typen
| Funktion | Syntax | Status |
|---|---|---|
| Typen | `text`, `buffer`, `cursor`, `bigtext`, `thing` (Objekt mit Fächern `items`/`fields`/`value`; ersetzt bigdata, list, record) | fest (Objekt-Idee), Details vorl. |
| Variable anlegen | `init TYPE NAME`, `init counter X` | fest |
| Zuweisen | `save V as NAME`, `NAME = V` (neu), `save V to NAME` | fest / vorl. |
| `as such` | `init text X as such`, `save X as such` | fest |
| `as such` mit Aktion | `as f()` | fest |
| `as such` mit Schreibweise | `as name: "Adam Brown"`, lesen `field name of X`, ohne Angabe automatisch „Adam Brown" | vorl. (neu) |
| record, list | `init record R`, `init list L`, `field K of R`, `save V to field K of R`, `add V to L` | vorl. |
| thing (das eine Objekt) | `init thing D` (auch `bigdata`/`list`/`record`), `item N of D` **ab 0**, `save V to item I of D`, `field K of D`, `items/value/fields of D`, `size of X` | vorl. |
| Variable nicht deklarieren | `cinput`, `buffer` brauchen kein `init`; Aufruf/Speichern legt an | fest |
| Typ-Hinweis | `TYPE from X` | fest |

## 3. Rechnen und Vergleichen
| Funktion | Syntax | Status |
|---|---|---|
| Schulrechnung | `2 plus 3 times 4` (Punkt vor Strich) | vorl. |
| Zeichen | `* / +` (neu); Minus bleibt Wort | vorl. |
| Prefix-Form | `plus A and B`, `minus`, `times`, `over`, `sqrt`, `floor`, `round X and N`, `sin`, `cos` | vorl. |
| Zähler | `up X [N]`, `down X [N]`, `mult X N`, `div X N` | fest |
| Addieren | `add X to Y`, `set X plus Y` | fest / vorl. |
| Vergleich | `compare A and B` → `lt`/`equal`/`mt`; Wörter `less than`, `equal to`, `more than`, `be` (neu) | fest |
| Zufall, Zahl | `random A and B`, `number X` | vorl. |
| Division durch 0 | teilt still durch 0.001 | vorl. |
| Mehrfache Argumente verschachtelt | bewusst offen | offen |

## 4. Entscheidungen und Schleifen
| Funktion | Syntax | Status |
|---|---|---|
| if-Kette | `if A lt B X lest A mt B Y lest chaos Z` | fest (Details vorl.) |
| `elif`, `default`, Subjekt übernehmen | `if a be 1 X elif 2 Y default Z` | vorl. (neu) |
| `do` optional | `if ... do X` | vorl. |
| if als Wert (Ternär) | `save if ... as V`, als letzte Zeile | vorl. |
| Ternär mitten im Ausdruck, geschachtelt | `write if ...` | fehlt |
| Mehrere Anweisungen pro Zweig | `if` nimmt eine Anweisung | fehlt |
| `lest be` | `write X lest buffer be No` | vorl. |
| Endlosschleife | `loop A and B` | fest |
| Schleife bis | `loop until X equals Y:` | fest |
| Zählschleife | `for N:`, `for N with n:` (n zählt ab 0) | vorl. |
| Für jedes | `for each NAME in WERT:`, `break` | vorl. |
| `continue` | – | fehlt |
| `while BEDINGUNG` | nur `loop until` | fehlt |

## 5. Funktionen
| Funktion | Syntax | Status |
|---|---|---|
| Definieren | `fn NAME [with a and b]:`, `with a, b` | fest |
| Aufruf | `exec NAME`, `exec NAME "a", b`; ohne `exec` (neu) | fest / vorl. |
| Verschachtelt | `say_text load_file "x"` (ein Argument) | fest |
| Ergebnis | letzte Zeile, `return [X]` = `cancel [X]` | fest / vorl. |
| Fehlende Parameter | aus gleichnamiger Variable | fest |
| Referenz | `fn f with ref a, b:` | vorl. |
| Inline | `fn multi with n: 4*n` | vorl. (neu) |
| Ohne `fn` | `mult with a and x: a*x` | vorl. (neu) |
| Spezialisierung | `mult3 with x: a = 3` | vorl. (neu) |
| Namenlose Funktion als Wert (`with n: n*2`) | – | fehlt |
| Funktionen als Argument (`map`, `filter`) | – | fehlt (ungeprüft) |
| Standardwerte für Parameter | – | fehlt |
| Mehrere Rückgabewerte | – | fehlt |
| Rekursion | wahrscheinlich möglich, kein Test | ungeprüft |
| Namensräume | keine, alles global | bewusst |

## 6. Ein-/Ausgabe, Dateien
| Funktion | Syntax | Status |
|---|---|---|
| Ausgabe | `write X to console`, `write A and B`, `put X` (ohne Zeilenumbruch) | fest / vorl. |
| Zeilenweise | `write bigtext X to console` | fest |
| Eingabe | `cinput` (live, Taste für Taste), `read_stdin` | fest / vorl. |
| Tasten | `on key NAME do FUNC`, `on key BASIC ACTION`, `keypress` | fest |
| Laden | `load F` (Smart Loader) | fest |
| Speichern | `save X to "datei"`, `... as file`, `... as file as EXT` | fest |
| Anhängen, Existenz | `append_file`, `file_exists` | vorl. |
| Ordner einlesen | `get NAME as such from FOLDER`, `NAME.hero.blend` | vorl. |
| Verzeichnis | `change_dir`, `current_dir` | vorl. |
| Datei als JSON erkennen | `load`/`save` erkennen `.json` nicht selbst | fehlt |
| Binärdateien | – | fehlt |

## 7. Text und Daten
| Funktion | Syntax | Status |
|---|---|---|
| Zeilen | `first of`, `last of`, `line N of X`, `delete last of`, `save X to line N of T` | vorl. |
| Wörter | `word_of T and N`, `rest_of T and N` | vorl. |
| Alltagswörter | `upper`, `lower`, `trim`, `replace`, `contains`, `join`, `fill` | vorl. |
| Zahlen ↔ Text | `numbers_of`, `text_of D and A and B` | vorl. |
| JSON | `json_of`, `json_from`, CSV `csv_from` | vorl. |
| Datum | `today`, `now`, `timestamp` | vorl. |
| Textstück (`slice`), Länge, Suchen mit Position | – | fehlt |
| Sortieren, Filtern, Umkehren von Listen | – | fehlt |
| Map/Wörterbuch als eigener Typ | nur `record` | teilweise |
| Reguläre Ausdrücke | nur über `lib\lexer.alb` | teilweise |

## 8. Module und Pakete
| Funktion | Syntax | Status |
|---|---|---|
| Bibliothek laden | `use NAME` (`lib\`, `~/.albus/packages`, `albus_packages\`) | fest |
| Eigene Datei | `use "file.alb"` | vorl. |
| Paketverwaltung | `python pkg.py init/add/remove/list/update/verify/pack/test/search`, `albus.lock` | vorl. |
| Pakete | `ui`, `theme-whatsit`, `auth`, `i18n` (Registry) | vorl. |
| Bibliotheken (`lib\`) | `cursor`, `keys`, `files`, `editor`, `yesno`, `assets`, `cube3d`, `raycast`, `lexer`, `car` | fest/vorl. |

## 9. Web und Datenbank
| Funktion | Syntax | Status |
|---|---|---|
| Server | `serve PORT`, `on path "/x" do FUNC`, `/user/:id` | vorl. |
| Seiten | `webpage`, `param`, `request_path`, `request_method`, `redirect`, `share`, `own_path` | vorl. |
| Antwort als JSON | Seite gibt `json_of ...` zurück | vorl. |
| Sitzungen, Cookies | `session_set/get/clear`, `set_cookie`, `cookie` | vorl. |
| HTML-Sicherheit | `Safe`-Text, automatisches Escapen | vorl. |
| SQLite | `db_open`, `sql_run`, `sql_rows`, `sql_name` | vorl. |
| Passwörter | `password_hash`, `password_ok`, `random_token` | vorl. |
| HTTP holen | `fetch URL` | vorl. |
| Programm starten | `run_command` | vorl. |
| HTTPS | – | fehlt |
| POST-JSON lesen | – | fehlt |
| Sitzungen dauerhaft | nur im Speicher | fehlt |

## 10. Grafik, Ton, Hardware
| Funktion | Syntax | Status |
|---|---|---|
| Raycaster (eingebaut) | `load_level`, `move`, `turn`, `show_view`, `player_x/y/angle`, `play` | vorl. |
| Raycaster in albus | `cell`, `start_frame`, `draw_column`, `show_frame`, `lib\raycast.alb` | vorl. |
| Fenster | pygame (`cubewin.py`), Maus, Feuer-Effekt (`fire`) | vorl. |
| Türen, Gegner, `.blend`-Modelle, andere Tonformate | – | fehlt |
| Fernsteuerung | `connect`, `send`, `wait`, `disconnect`, `connect "sim"` | vorl. (Kabel ungetestet) |
| Auto-Hardware | Sketch `examples\car\car.ino` | nicht gebaut |

## 11. Fehler, Tests, Werkzeuge
| Funktion | Syntax | Status |
|---|---|---|
| Vorab-Prüfung | `--check [--json]` (unbekannte Namen, Formen) | vorl. |
| Tests in albus | `test "name":`, `expect X equal\|lt\|mt Y`, `--test` | vorl. |
| Fehler abfangen (try/catch) | – | fehlt |
| Eigene Fehler werfen | – | fehlt |
| Editor-Terminal | `tools\diagram.py . --serve` (live, Tests grün/rot) | vorl. |
| Lern-Sandbox | `sandbox.html`, Quelle `tools\sandbox.tpl.html`, `tools\lessons.py` | vorl. |
| Sandbox-Lücken | spiegelt nicht: Web, JSON, `ref`, `use "datei"`, alle Neuheiten vom 2026-12-09 | offen |
| Testsuite | `tests\run-tests.ps1` (247 grün, 1 alt rot: `example_sights_oneline`) | – |
| Benchmarks | `bench\ERGEBNIS.md` (~80 000 Schleifenrunden/s) | – |

## 12. Speicher und Sicherheit
| Funktion | Status |
|---|---|
| Keine manuelle Speicherverwaltung, Python-GC | fest |
| Keine Pointer, nur `ref`-Parameter | fest |
| Typ- und Namens-Checks im Kern | fest (Ziel) |
| Typen erkennen statt deklarieren (Stufe 4) | fehlt |

## 13. Plattform und Zukunft (Roadmap)
| Stufe | Inhalt | Status |
|---|---|---|
| 1–2g | Interpreter, Editor, Bibliothek, cube3d, Web, Fernsteuerung | fertig (vorl.) |
| 3 | Echter Parser (AST) | zurückgestellt (2026-12-04: bleibt Token-Cache) |
| 4 | Typen und Sicherheit | offen |
| 5 | Kompilieren (Bytecode/Rust) | sehr spät |
| 6 | Selbst bauen (Rust, Self-Hosting) | später |
| Offen | Groß/Klein-Regel, Module-Entscheidung, Ownership, Zielgruppe | offen |

## 14. Was wirklich noch zu tun ist (Vorschlag, nach Nutzen)
1. **Funktionen als Werte** (namenlos, `map`/`filter`) – ungeprüft, ob Funktionen überhaupt weitergegeben werden können.
2. **Fehlerbehandlung** (try/catch-Ersatz, im albus-Stil z. B. `try … lest chaos`).
3. **Listen-/Text-Werkzeuge**: sortieren, filtern, Länge, Textstück, suchen mit Position.
4. **Schleifen**: `continue` und eine `while`-Form (`for N with n:` gibt es schon).
5. **`if` mit Block** (mehrere Anweisungen pro Zweig, geschachtelt).
6. **Sandbox nachziehen** für alles vom 2026-12-09 und `ref`.
7. **Vorläufiges festzurren**: Gilbert entscheidet, welche `vorl.`-Regeln `fest` werden (Voraussetzung für Stufe 5).
8. **Veralteter Test** `example_sights_oneline` klären.
9. **Dokumentation/Tests** der neuen Kurzformen in CLAUDE.md (Tabelle schon da) und Sandbox.
10. Stufe 4 (Typen erkennen) nach Entscheidung zu Groß/Klein-Regel.

# albus – rules for writing albus programs

albus is Gilbert's own programming language: Python style, high-level, imperative, plain English,
a mix of Python, Rust and common sense. Interpreter: `python albus.py file.alb` (Stage 1-2, see ROADMAP.md).
Source of truth for decisions: IDEE.md. Reference programs: basic_examples.md and examples\.

Status tags: **[fixed]** = Gilbert decided it. **[provisional]** = my placeholder, ask or mark when used.

## Foundation [fixed, important]
**albus is based on sheer common sense.** Every rule, keyword and default must be what a sensible person would expect without reading a manual. When a design choice is unclear, pick the one that common sense says. If a rule needs a long explanation, it is probably the wrong rule.

## Purpose [fixed, important]
**albus is a better Python: hyper-imperative.** You just say what you want by calling modules and you get it, period.
**It is also a mix of Python and Docker:** you write down the recipe and you are done. A program is a recipe, not a construction manual.

## Audience [fixed, important]
**albus is for programmers wise enough not to prove how smart they are.** No code just to show off: no clever tricks, no needless abstraction. Get the job done, nothing more.

## Core principle [fixed]
**Never write something clear twice.** Anything that is always the same (checks, types, exit handling,
passing the cursor around) lives once in the core and is implicit in programs. If a program needs
an `if` only to do the obvious, the language is missing a keyword – add a keyword, not the `if`.

## Style [fixed]
- Everything lowercase: `prog`, `init`, `fn`, `exec`, `loop`, `add`, `save`, `write`, `return`.
- Reads like English sentences. Prefer a word over a symbol. Cool wording is allowed (`lest be`).
- 4-space indentation, blocks end with `:` on the header line.
- `#` starts a comment. Comments are only labels (`#def`, `#use`, `#say_text`), not code.
- No brackets for calls: `say_text "bla"`. Nested: `say_text load_file "level.txt"`.
- Parameters: `fn name with a and b:` or `with a, b:` (both valid). No parameters: `fn name:`.
- Texts and file names are always in double quotes. Names are unquoted.

## Keywords
| keyword | meaning | status |
|---|---|---|
| `prog NAME:` | program block, holds init/fn/exec | fixed |
| `init TYPE NAME` | create variable, start value empty | fixed |
| `init text X as such` | X holds the text "X" | fixed |
| `... as such as f()` | the value "X" later triggers function `f()` | fixed |
| `save X as such as name: "Adam Brown"` | X holds "X"; `field name of X` gives "Adam Brown" | provisional |
| `if a be 1 A elif 2 B default C` | `elif` = `lest`, `default` = `lest chaos`, `be` = equal; a branch without its own `a be` reuses the first | provisional |
| `fn f with n: n*2` / `f with n: n*2` | inline function; `fn` may be left out | provisional |
| `mult3 with x: a = 3` | specialization: a function of the same parameters plus `a`, with `a` fixed | provisional |
| `NAME = VALUE` | like `save VALUE as NAME`; `*` `/` `+` mean times, over, plus | provisional |
| `move "east"` / `LINE xN` / `LINE xN and start with V` | bare call without `exec`; repeat N times; with `start with` the first free name counts from V | provisional |
| `init cursor NAME at 0,0` | cursor (row, col) | fixed |
| `fn NAME [with ...]:` | function | fixed |
| `exec NAME` | call a function (taste) | fixed |
| `loop A and B` | repeat A, B endlessly; ends via exit trigger | fixed |
| `save VALUE as NAME` | same as `NAME = VALUE`; `save 5 as x`; VALUE may be an `if` ternary | fixed |
| `add X to Y` | smart function: reads X, adds to Y | fixed |
| `add X to Y lest be Z` | add unless X equals Z (then Z's trigger runs) | fixed |
| `write X to console` | print | fixed |
| `write bigtext X to console` | print line by line, cursor-aware | fixed |
| letzte Zeile = Ergebnis | die letzte Zeile einer Funktion ist ihr Ergebnis, `return` ist dafür nicht nötig; `TYPE from X` nennt den Typ einmal (`buffer from load fname`) | fixed |
| `return [X]` = `cancel [X]` | Funktion sofort verlassen, optional mit Wert (X darf ein Ternär sein: `return if n lt 0 cancel -1 lest chaos n`); steht auch als `if`-Zweig (`if n lt 0 cancel`); Fehler außerhalb einer Funktion | provisional |
| `if A lt B X lest chaos Y` als Wert (Ternär) | der Zweig, der stimmt, ist der Wert: als letzte Zeile einer Funktion oder `save if ... as V`; ohne passenden Zweig leer. Ternär ist der Normalfall statt mehrerer Fälle | provisional |
| `load F` | smart loader, a framework of hidden checks | fixed |
| `cinput` | read user input (live, key by key in a terminal) | fixed |
| `use NAME` | load standard library `lib\NAME.alb` | fixed |
| `save X to "file"` | write to a file (counterpart of `load`; empty name = `untitled.txt`) | fixed |
| `save X to NAME` | no quotes, no `as file`: set variable NAME (e.g. `save cinput to buffer`) | fixed |
| `save X to NAME as file` | write to the file whose name is in NAME (`"x.txt"` in quotes needs no `as file`) | fixed |
| `save X to NAME as file as EXT` | like above, appends `.EXT` to the name unless it already ends with it (`"notiz"` -> `notiz.md`) | fixed |
| `up X [N]`, `down X [N]`, `mult X N`, `div X N` | `X = X + N`, `- N`, `* N`, `/ N`; ohne N bei up/down = 1; mult/div brauchen N; `div` durch 0 teilt still durch 0.001 | fixed |
| `exec NAME "a", b` | call with values | provisional |
| `write A and B to console` | `and` joins with one space; no `to` = console | fixed |
| `write ConfirmYes lest buffer be No [lest chaos]` | texts are named Prefix+Answer (ConfirmYes/ConfirmNo/ConfirmChaos); answer picks the text, case ignored, `chaos` = anything else, without it nothing is written | provisional |
| `init counter X` | counter starts at 0 | fixed |
| `compare A and B` | returns `lt`, `equal` or `mt` | fixed |
| `if A lt B X lest A mt B Y lest chaos Z` | first true branch runs; also `less than`, `more than`, `equal to`; `do` after the check is optional (old style still works); the action is one statement (a bare function name works); no `lest` inside an action | `if` fixed, details provisional |
| `first of X`, `last of X`, `line N of X` (from 0) | one line of a text | provisional |
| `delete last of X` | remove the last line of a text, cursor follows | provisional |
| `random A and B`, `number X` | random whole number (inclusive); text to number (nonsense becomes 0) | provisional |
| `loop until X equals Y:` | indented block repeats until X = Y (inside a `fn`) | fixed |
| `on key BASIC ACTION` | wait for one key of BASIC (return, space, arrows), then run ACTION (e.g. `up count`) | fixed |
| `// comment` | works like `#` | provisional |
| `on key NAME do FUNC` | bind a key to a function; names: `ctrl_o`, `left`, `right`, `up`, `down`, `home`, `end`, `delete` | fixed |
| `get NAME as such from FOLDER` | read all files of FOLDER into a collection NAME, keyed by local file name; read one with `NAME.hero.blend` | provisional |
| `2 plus 3 times 4` | write maths like at school: `times`/`over` before `plus`/`minus`, left to right (= 14). A function takes one thing as argument: `sqrt 16 plus 1` is 5.0. Preferred form; the prefix form below still works | provisional |
| `plus A and B`, `minus`, `times`, `over`, `sqrt X`, `floor X`, `round X and N`, `sin X`, `cos X` | arithmetic in prefix style (like `random A and B`); angles in degrees; `over` by 0 quietly divides by 0.001 (no error) | provisional |
| `-5`, `-0.25` | negative number literal | provisional |
| `init thing D` (also `bigdata`/`list`/`record`), `add V to D`, `item N of D`, `save V to item I of D`, `size of X` | one object type `thing` (fest: Gilbert 2026-12-09) with compartments `items` and `fields` (a single value is `item 0`; `value of X` reads it; a number acts like a thing with one item: `item 0 of 5`, `size of 5` = 1, `for each` runs once, a one-number thing calculates like that number; text stays lines); `item` counts **from 0**; takes any value; `size of` works on things, collections and texts (lines) | provisional |
| `set X plus Y` | same as `add Y to X` (changes the real X) | provisional |
| `load_level F`, `move D`, `turn DEG`, `show_view`, `keypress`, `play SOUND`, `player_x`, `player_y`, `player_angle` | raycaster built-ins (`open_window` forces the window even without a terminal; real window with textured walls via `cubewin.py`/pygame in a real terminal; ASCII view when piped or `ALBUS_WINDOW=0`; `ALBUS_KEYS="w,d,q"` feeds keys for tests; moving the mouse turns the camera (0.15 deg/pixel, mouse is grabbed); esc/q/ctrl_x/closing the window quit; `play` uses pygame.mixer); `keypress` waits for a key and runs its `on key` action; `play` is silent when not in a real terminal; variables `view_width`/`view_height` set the size | provisional |
| `cell X and Y`, `start_frame`, `draw_column COL and DIST and SIDE and KIND and HIT`, `show_frame` | building blocks to write a raycaster in albus itself (`lib\raycast.alb`): `cell` = 0 free / wall kind of a tile, `draw_column` notes one wall column (HIT 0..1 = texture position), `show_frame` shows them (window or ASCII); `view_columns` = number of columns (default 160); a user `fn show_view` replaces the built-in one | provisional |
| variable `fire` (0..1), file names `*_loop.wav`, key name `tick` | window only: `save 1 as fire` makes the whole level burn (glowing walls, flames at the wall foot, smoke ceiling, embers, flicker); while `fire` is on the window sends a `tick` key every ~90 ms so the flames move without input; a sound whose file name ends in `_loop.wav` loops and does not start twice. Example: `examples\fahrenheit451.alb`, assets from `tools\make_f451_assets.py` | provisional |
| `read_stdin`, `numbers_of TEXT`, `text_of D and FIRST and LAST` (from 0, both inclusive), `put X` | bytes and raw text for scanners (`lib\lexer.alb`): all of stdin as bigdata of bytes; `"1 2 3"` to bigdata; bytes FIRST..LAST (from 1, inclusive) as text; print without newline. Not in the sandbox: `read_stdin` only sees the stdin box | provisional |
| `on path "/x" do FUNC` | web page: FUNC answers requests for `/x`; its parameters are filled from the address or form with the same name (missing = empty). Unknown path: 404 (or your `fn not_found`); a failing page: 500, the server runs on; `exit` in a page stops it. Not in the sandbox | provisional |
| `serve PORT` | start the web server on 127.0.0.1 (`ALBUS_WEB_HOST` changes the address; port 0 = any free port). Tests: `ALBUS_WEB_REQUESTS="GET /;POST /add?text=x"` plays requests without a socket | provisional |
| `webpage TITLE and BODY`, `join A and B`, `param NAME`, `request_path`, `request_method`, `redirect "/path"`, `share "folder"` | page helpers: full HTML page with plain style; text glue; request value (always HTML-escaped); the current request; 303 to an own path only; serve files from a folder | provisional |
| `\"`, `\\`, `\n` in a string; `"""` ... `"""` | a string can hold `"` (write `\"`), a backslash (`\\`) and a new line (`\n`). `"""` text may span lines: the first/last empty line is dropped and the common indentation removed; `#` and `//` inside strings are text | provisional |
| `fill TEXT` | `{name}` becomes the variable (HTML-escaped), `{!name}` raw (only for already safe HTML); other braces (CSS) stay; an unknown name is an error with the line | provisional |
| `fn f with ref a, b:` | `ref` parameter = reference like C++ `&`: the caller passes a variable (a plain value is an error), changes inside change the original; other parameters stay copies. No pointers. Not in the sandbox | provisional |
| `for N:` + indented block | runs the block N times (N = number, name or calculation; 0 = never; text = error with line); `break` and `cancel` work inside | provisional |
| `for each NAME in WERT:` + indented block, `break` | loop over the lines of a text / items of a bigdata or list; `break` leaves the nearest loop (also `loop until`), only inside a loop of the same function | provisional |
| `save X to line N of TEXT` | replace line N (from 0) of a text; out of range = error with line | provisional |
| `connect "ip:port"` / `connect "COM3"`, `send TEXT`, `wait SECONDS`, `disconnect` | remote control: WLAN = TCP, cable needs pyserial; `send` adds a newline; `lib\car.alb` (`forward`, `left`, `stop`, `drive_for`), sketch `examples\car\car.ino` | provisional |
| `connect "sim"` | virtual car in the loaded cube3d level (`load_level` first): same commands F/B/L/R/S, `wait` drives it (1 tile/s, 90°/s, stops at walls); window shows first-person view + top-down minimap with trail; example `examples\car\sim.alb` | provisional |
| `use "file.alb"` | import an own file (relative to the file that uses it, each once, cycles are fine; errors name the file). Not in the sandbox | provisional |
| `#lang de` / `fr` / `es` / `pt` (erste Zeile) | die Datei darf Schlüsselwörter in dieser Sprache schreiben (`schreibe x zu konsole`); `lang.py` übersetzt jede Zeile vor dem Lauf ins Englische, Texte in `"..."` und Kommentare bleiben. Wortlisten: `lang\*.json` (neue Sprache = neue Datei). Umlaute dürfen als ae/oe/ue fehlen, Namen werden zu ASCII (`größe` = `groesse`). Jede Datei hat ihre eigene Sprache. Beispiele `examples\hallo.de.alb`, `examples\salut.fr.alb`. Noch nicht in der Sandbox | provisional |
| `save Y as copy of X [with:]` + indented `a = 1` lines (or `with a = 1, b = 2`) | Y is a deep copy of X; only the named fields change (`a`, `b`, or `items`), X stays as it was | provisional |
| `init record R`, `init list L` (= `thing`), `save V to field K of R`, `field K of R`, `items of X`/`fields of X`, `add V to L`, `json_of V`, `json_from TEXT` | JSON-like values: `field` of a missing key is `""`; `json_from load "x.json"` / `save json_of V to "x.json"` (`load`/`save` do not detect `.json`); a page that returns `json_of ...` is sent as `application/json`. Not in the sandbox | provisional |
| `session_set NAME and V`, `session_get NAME`, `session_clear`, `set_cookie NAME and V`, `cookie NAME` | per-visitor memory (cookie `albus_sid`, HttpOnly, SameSite=Lax, in memory only, max 1000) and own cookies; `cookie` is HTML-escaped. Not in the sandbox | provisional |
| `on path "/user/:id" do FUNC` | path pattern: `:id` fills the parameter `id` (URL-decoded, HTML-escaped by `param`, not empty); exact paths win; path values beat `?id=`. Not in the sandbox | provisional |
| `begin NAME` | (from `lib\lexer.alb`) switch the scanner start condition; NAME is a variable holding 1, 2, ... | provisional |
| names that start with a digit | `3dmodels` is one name (not `3` + `dmodels`) | provisional |
| `use NAME`, Pakete | `use NAME` sucht in dieser Reihenfolge: `albus_packages\NAME` (von der Datei aus nach oben), dann `~/.albus/packages` (oder `ALBUS_PACKAGES`), dann `lib\NAME.alb`. Ein Paket ist ein Ordner mit `albus.json` + `main.alb` oder eine einzelne `NAME.alb`. Namen nur `[A-Za-z0-9_-]` (kein `use ../x`). Verwaltung: `python pkg.py init/add/remove/list/update/verify/pack/test/search` (Registry = Ordner `registry\NAME\VERSION`, `ALBUS_REGISTRY`), Versionen `1.2.3`, `^`, `~`, `*`; `albus.lock` mit sha256. **Web-Seiten, CSS und HTML gehören in Pakete (`ui`, `theme-whatsit`), nie in den Kern.** Es gibt keine Namensräume: alle Namen sind global | provisional |
| `Safe`-Text, `own_path "/x"` | `param`, `cookie`, `fill` liefern schon HTML-sicheren Text; `fill` sichert ihn nicht zweimal. Für Datenbank und Passwörter wird er zurückgewandelt. `own_path` gibt nur eigene Pfade zurück (kein `//`, Backslash, `http:`), sonst Fehler; `redirect` und `ui` nutzen es | provisional |
| `db_open "app.db"`, `sql_run SQL and WERTE`, `sql_rows SQL and WERTE`, `sql_name TEXT` | SQLite (nur Standardbibliothek, `dbx.py`). Werte nur über `?` (nie in den SQL-Text kleben); WERTE = ein Wert, eine `list` oder `""`. `sql_run` gibt neue id/Zeilenzahl, `sql_rows` eine list aus records. Datei nur im Projektordner. `sql_name` prüft Tabellen-/Spaltennamen. Nicht in der Sandbox | provisional |
| `password_hash P`, `password_ok P and HASH`, `random_token` | pbkdf2-sha256 mit Salz (`pbkdf2$200000$...`); `password_ok` gibt 1/0; `random_token` ist ein zufälliger URL-sicherer Text | provisional |
| `change_dir "ordner"`, `current_dir`, `word_of TEXT and N`, `rest_of TEXT and N` | für Shells: Ordner wechseln (Ergebnis leer, sonst der Grund; ohne Name = Home), aktueller Ordner, N-tes Wort (ab 1, sonst leer), alle Wörter ab N. Zusammen mit `cinput`, `put` und `run_command` (läuft in diesem Ordner, 30 s) ein Mini-Bash: `examples\shell.alb` (`cd`, `pwd`, `echo`, `help`, `exit`, sonst Programm). Nicht in der Sandbox | provisional |
| `fetch URL`, `run_command TEXT`, `append_file TEXT and DATEI`, `file_exists DATEI`, `today`, `now`, `timestamp`, `csv_from TEXT`, `upper T`, `lower T`, `trim T`, `replace T and A and B`, `contains T and P` | everyday-word library (built-ins). `fetch` 10 s / 2 MB, `run_command` 30 s; `file_exists`/`contains` give `yes`/`no`. Not in the sandbox | provisional |
| "Meintest du ...?" | a line starting with an unknown word that is close to a known name (difflib, 0.75) is an error with a suggestion; no similar name = no complaint | provisional |
| `test "name":` + indented block, `expect X equal\|lt\|mt Y` | test blocks are skipped by a normal run; `expect` only inside `test`; a failed `expect` makes that test red with line. Not in the sandbox | provisional |
| `python albus.py --check [--json] FILE`, `--test [--json] FILE` | check before start / run all tests; exit code 0 = all fine; JSON `{ok,error,line,tests:[{name,line,ok,msg,calls,out}]}` | provisional |
| editor terminal (`tools\diagram.py . --serve`) | page runs the program live (rerun on change, streaming, input line, stop); check first and mark the bad line; tests green/red on function cards. POSTs need a local Origin (run_command = remote execution otherwise) | provisional |

## Standard library (`lib\`) [fixed]
Projects `use` it instead of re-writing it. Put everything that is always the same here.
`cursor` (cursor at 0,0), `keys` (default keys: `ctrl_o` save, `ctrl_x` exit), `files` (`save_file`,
`file_name`), `editor` (text editor core: input, show, run), `yesno` (YesNo, ConfirmYes/No/Chaos, `handleConfirm`).
`assets` (`load_models`, `load_textures`, `load_sounds`, `load_levels`: each is `get NAME as such from folder`; the collections are named
`3dmodels`, `textures`, `sounds`, `levels`), `cube3d` (uses assets; WASD/arrows, q or ctrl_x quit; `exec run_game`). A new asset kind = 2 lines in `lib\assets.alb`.
`raycast` [provisional] (the raycasting itself in albus: DDA per column; `use raycast` after `use cube3d` replaces the fast built-in `show_view`; new variables in a `fn` are local, so shared ones are declared with `init` at the top).
`lexer` [provisional] (scan engine for scanners made by `ft_lex --lang=albus`: longest match, tie-break, `^`/`$`, trailing context; the generated file holds only tables and `fn yy_rule_N`, then `exec yylex`).
`cinput` and `buffer` need no `init` (calling or saving defines them). `lest` always means "otherwise". A project overrides only what differs.
Before writing project code, check `lib\` – if the thing exists there, `use` it.
New library file = new rule here. Example project: `prog x:` / `use editor` / `exec run`.

## Memory [fixed]
No manual memory management, ever: albus has no free/delete for memory. Everything is cleaned up automatically (the interpreter relies on Python's garbage collector). No pointers; references only as `ref` parameters, so there is nothing dangling: a reference lives only for the call and names a live variable.

## Imports [provisional]
`use NAME` is the import (loads `lib\NAME.alb`, each library once). No second keyword.

## Types [fixed]
`text`, `buffer`, `cursor`, `bigtext` (array of lines), `thing` (one object: items/fields/value; replaces bigdata, list, record [provisional]).
Types are named once at `init`/`return ... from`, never repeated. `load` returns a buffer.

## Operators [fixed, details open]
- `add value to target` is defined in albus itself: `set target plus value`. It changes the real
  value of `target` (no copy), e.g. `add 1 to counter`.
- Comparisons read as words: `less than` (`lt`), `equal to` (`equal`), `more than` (`mt`).
- `if a lt b X lest a equal b Y lest a mt b Z` – chain; `lt`/`mt` are shorthand.
  Use `if` only for real decisions, never for the obvious (see core principle).

## Implicit rules [fixed unless tagged]
- A missing function parameter is filled from the variable with the same name
  (`loop a_cinput and show_total_text` passes `cursor` by itself).
- The cursor moves to the end of the text after `add` to a text. [provisional]
- `add` to a text appends a new line. [provisional]
- `exit` is defined once (`init text exit as such as exit()`); programs never write `if x == "exit"`.
- Safety checks (missing file, unknown name, wrong type) belong to the core, not to the program.

## How I (Claude) write albus programs
1. Start from `basic_examples.md`; copy its shape (`prog`, `init`s, small `fn`s, `exec run`).
2. Small functions with one job, named like the thing (`r_cinput` reads, `a_cinput` adds, `show_...` shows).
3. Use `as such`, `lest be`, `bigtext` and implicit parameters instead of writing checks by hand.
4. Use only keywords from the table. If a program needs something not defined, **do not invent syntax
   silently**: pick the smallest extension, mark it `[provisional]` in IDEE.md, and tell Gilbert.
5. Never add `if`, brackets or type declarations "to be safe". Less code is correct.
6. Put new programs in `examples\NAME.alb`, run them with `python albus.py`, fix until they run
   (pipe input for interactive ones: `"a","exit" | python albus.py examples\x.alb`) – then hand over.
7. When a program works and teaches a rule, add the rule here and a decision line to IDEE.md.

## Not defined yet (ask before using)
What `compare` returns, `save` to file,
`key`/`screen`, arrow keys and editing inside text, multiple arguments in nested calls (keep it simple),
Rust-style ownership. (Error messages always name the line: `Zeile N`, in a used file `Zeile N in file`.)

## Working rules
- Notes in German or English, Gilbert reads both. Keep explanations short and simple.
- Shell: pwsh only, no `.sh` files.
- Gilbert runs git himself; never commit or push.
- Ideas for albus go in IDEE.md, not here. This file holds rules only.

## Sandbox (Lern-Seite)
`sandbox.html` = eine Datei, offline, Lernen durch Wiederholung (Abschreiben -> Lücken -> aus dem Kopf, Leitner-Boxen 1-5 in localStorage).
Quelle: `tools\sandbox.tpl.html` (Oberfläche + Mini-Interpreter in JS) und `tools\lessons.py` (Lektionen; erwartete Ausgabe kommt von albus.py).
Neu bauen: `python tools\lessons.py`. Prüfung: `node tools\check-sandbox.js` (läuft auch in tests
un-tests.ps1).
Neue Sprachregel -> auch im JS-Interpreter der Vorlage nachziehen.

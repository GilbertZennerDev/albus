# albus – Sprachführer mit Beispielen

Alles, was albus kann, mit je einem kleinen Beispiel. Zum Lesen und Nachschlagen.
Starten: `python albus.py datei.alb`. Die Beispiele aus den Abschnitten 1–10 und 12 habe ich ausgeführt, die Ausgabe steht dabei.
Abschnitt 11 (Web, Fenster, Auto) ist nur beschrieben, dafür gibt es Dateien in `examples\`.
**[vorläufig]** = mein Platzhalter, du hast es noch nicht festgelegt. **[fest]** = von dir entschieden.

## 1. Grundlagen
```
# das ist ein Kommentar
// das auch
write "Hallo" to console        # Hallo
write "a" and "b" to console    # a b   (and = ein Leerzeichen dazwischen)
write "ohne to" and 5           # ohne "to" kommt es auf die Konsole
save 5 as x                     # x = 5   (save WERT as NAME ist wie "=") [fest]
write x to console              # 5
```
- Alles klein geschrieben, 4 Leerzeichen Einrückung, Blöcke enden mit `:`.
- Texte immer in `"..."`, Namen ohne Anführungszeichen.
- Texte können `\"` (ein Anführungszeichen), `\\` und `\n` (neue Zeile) enthalten.
- Mehrzeiliger Text [vorläufig]:
```
write """
    zwei
    zeilen
    """ to console
```

## 2. Rechnen
```
write 2 plus 3 times 4 to console     # 14  (Punkt vor Strich wie in der Schule)
write sqrt 16 plus 1 to console       # 5.0 (eine Funktion nimmt EIN Ding)
write plus 2 and 3 to console         # 5   (alte Schreibweise, geht noch)
write round 3.14159 and 2 to console  # 3.14
write floor 2.7 to console            # 2
write sin 90 to console               # 1.0 (Winkel in Grad)
write random 1 and 6 to console       # Zahl von 1 bis 6, beide inklusive
write number "42" to console          # 42  (Text -> Zahl, Unsinn wird 0)
write 5 over 0 to console             # teilt leise durch 0.001, kein Fehler
write -5 to console                   # negative Zahlen gehen
```

## 3. Hoch, runter, mal, geteilt (neu)
```
init counter c        # Zähler startet bei 0 [fest]
up c                  # c = 1     (ohne Zahl: +1)
up c 5                # c = 6
down c 2              # c = 4
mult c 10             # c = 40    (mult/div brauchen eine Zahl)
div c 4               # c = 10
write c to console    # 10
add 3 to c            # auch ok: add X to Y ändert das echte Y [fest]
```

## 4. Entscheiden: if und Ternär
```
if x equal 5 do write "fünf" to console lest chaos write "nicht fünf" to console
```
- Vergleiche: `lt` / `less than`, `mt` / `more than`, `equal` / `equal to`.
- `lest` heißt „sonst“, `chaos` heißt „alles andere“. Der erste passende Zweig läuft. `do` ist optional.
- `compare A and B` liefert `lt`, `equal` oder `mt`.

**Ternär = der Zweig ist ein Wert** [vorläufig, du liebst es]:
```
save if x mt 3 "groß" lest chaos "klein" as groesse
write groesse to console       # groß

fn grade with n:
    if n lt 50 "schlecht" lest n lt 80 "ok" lest chaos "super"
write grade 90 to console      # super
```
Passt kein Zweig, ist der Wert leer.

## 5. Funktionen
```
fn add_two with a and b:        # oder: with a, b:
    a plus b                    # letzte Zeile = Ergebnis, kein return nötig
write add_two 3 and 4 to console   # 7
fn hello:
    write "hi" to console
exec hello                      # oder einfach: hello
```
- Aufruf ohne Klammern, verschachtelt: `say_text load_file "level.txt"`.
- Fehlende Parameter kommen aus der gleichnamigen Variable (implizit).

### Früh raus: cancel und return [vorläufig]
```
fn f with n:
    if n lt 0 cancel          # raus, ohne Wert
    write "positiv" to console
f -1      # (nichts)
f 1       # positiv

fn g with n:
    return if n lt 0 cancel -1 lest chaos n    # Ternär mit Ausstieg
    write "nie hier" to console
```
- `return X` und `cancel X` sind dasselbe: Funktion sofort verlassen, X ist das Ergebnis.
- Kurzform: `return X if BEDINGUNG or not` gibt X nur zurück, wenn die Bedingung stimmt. Stimmt sie nicht, wird das `return` übersprungen und die Funktion läuft weiter, z. B. `return "negativ" if n lt 0 or not`.

### Kurzschreibweisen [vorläufig]
```
fn move with dir "east", steps 1:      # Standardwerte: fehlt ein Wert, gilt der Standard
    write dir and steps to console
move                                    # Aufruf ohne exec (geht schon immer) -> east 1
for 3:                                  # for ohne Zähler-Namen
    write "x" to console
save 0 as a, b                          # ein Wert, mehrere Namen
if a is 0 write "null" to console else write "nicht null" to console
if a is not 0 write "?" to console      # is = equals, is not = ungleich, else = lest chaos
```
- Beide gehen auch als Zweig in einem `if`. Außerhalb einer Funktion: Fehler.

### Referenzen wie in C++ [vorläufig]
```
fn swap with ref a, ref b:
    save a as tmp
    save b as a
    save tmp as b
save 1 as x
save 2 as y
swap x y
write x and y to console       # 2 1
```
- `ref` = die echte Variable, nicht eine Kopie. Ohne `ref` bleibt alles eine Kopie.
- Beim Aufruf muss eine Variable stehen, kein Wert (`swap 1 2` ist ein Fehler).
- Keine Pointer. Nicht in der Sandbox.

## 6. Schleifen
```
for 3:                          # N-mal [vorläufig]
    write "hi" to console

save 2 as limit
for limit:                      # N darf Name oder Rechnung sein
    write "x" to console

save 0 as n
loop until n equals 3:          # bis Bedingung stimmt [fest]
loop 3 with n:                 # legt Zähler n an, läuft bis n equals 3; im Block zählt `up n` [vorläufig]
for 3 with n:                  # n zählt 0, 1, 2 [vorläufig]
fn bla: for 3 with n: write n      # alles in einer Zeile: nach `fn`, `for`, `loop`, `test` darf der Block hinter dem `:` stehen [vorläufig]
    up n

for each l in t:                # eine Runde pro Zeile / Eintrag [vorläufig]
    write l to console

for 10:
    if n equal 3 do break       # break verlässt die nächste Schleife
```
- `for 0:` läuft nie. `for "a":` ist ein Fehler mit Zeilennummer.
- `loop A and B` (ohne `until`) läuft endlos, bis ein Exit-Trigger kommt (Editor).

## 7. Daten und Texte
```
init text t
add "eins" to t                  # add hängt eine neue Zeile an [vorläufig]
add "zwei" to t
write first of t to console      # eins
write last of t to console       # zwei
write line 1 of t to console     # zwei (Zeilen zählen ab 0)
save "drei" to line 1 of t       # Zeile 1 ersetzen (ab 0)
delete last of t                 # letzte Zeile weg
write size of t to console       # 1

init thing d                     # thing = das eine Objekt (bigdata/list/record sind Namen dafür) [vorläufig]
add 4 to d
add 7 to d
write item 1 of d to console     # 7   (item zählt ab 0)
save 9 to item 0 of d
write size of d to console       # 2

init record r                    # wie ein JSON-Objekt
save "Gil" to field "name" of r
write field "name" of r to console   # Gil (fehlender Schlüssel = "")
write json_of r to console       # {"name": "Gil"}
init list L
add 1 to L
add 2 to L
write json_of L to console       # [1, 2]
write json_from "{\"a\": 1}" to console
```
- Typen: `text`, `buffer`, `cursor`, `bigtext`, `thing`, `counter`. `thing` hat Fächer: `items` (die Liste, ab 0), `fields` (Namen); ein einzelner Wert ist `item 0`; `init bigdata|list|record` machen dasselbe `thing` [vorläufig]. Lesen: `field K of X`, `items of X`, `fields of X`.
- `init thing T as list with a, b, c` füllt die Liste gleich beim Anlegen (freie Wörter sind Text). Ein einzelner Wert ist `item 0`, `value of X` liest ihn. Ein `thing` hat keinen Typ. Eine Zahl verhält sich wie ein `thing` mit einem Eintrag: `item 0 of x` und `size of x` (= 1) gehen, `for each` läuft einmal, und ein `thing` mit einer Zahl rechnet wie diese Zahl. Text bleibt bei `line N`.
```
init thing kinds as list with text, bigdata, reference
write size of kinds to console   # 3
write item 2 of kinds to console # reference
```
- Kopie mit gezielten Änderungen [vorläufig]: `save Y as copy of X with:` macht eine tiefe Kopie von X als Y und setzt danach nur die eingerückten Felder neu. X bleibt unverändert. Ohne `with` ist es eine reine Kopie.
```
init record x
save 1 to field "a" of x
save 2 to field "b" of x
save y as copy of x with:
    a = 9
    b = 5
write field "a" of y to console   # 9
write field "a" of x to console   # 1
```
- `init text X as such`: X enthält den Text „X“.
- `write ConfirmYes lest buffer be No lest chaos`: Texte heißen Präfix+Antwort, die Antwort wählt den Text.
- Achtung: `size` ist als Wort belegt (`size of d`), nenne keine Variable so.

## 8. Dateien und Eingabe
```
save "inhalt" to "datei.txt"             # schreiben
save x to name as file as txt            # Name steht in Variable, .txt wird angehängt
save cinput to buffer                    # eine Eingabe in buffer
write load "datei.txt" to console        # lesen (liefert einen buffer)
get models as such from "assets"         # alle Dateien eines Ordners; lesen: models.hero.blend
write fill "Hallo {who}" to console      # {name} wird eingesetzt, {!name} roh
```
- `cinput` liest live, Taste für Taste, im Terminal.
- `on key ctrl_o do save_file`: Taste an Funktion binden. `on key BASIC up count` für einfache Tasten.

## 9. Mehr Dateien: use
```
use editor              # lib\editor.alb laden (jede Bibliothek nur einmal)
use "meine_datei.alb"   # eigene Datei, relativ zur aktuellen
exec run
```
Bibliotheken in `lib\`: `cursor`, `keys`, `files`, `editor`, `yesno`, `assets`, `cube3d`, `raycast`, `lexer`, `car`.
Texteditor in drei Zeilen: `prog x:` / `use editor` / `exec run`.

## 10. Speicher [fest]
Kein `free`, kein `delete` für Speicher. Alles wird automatisch aufgeräumt, nichts hängt, es gibt keine Pointer.
Das eigene `delete last of t` löscht nur eine Textzeile.

## 11. Nur beschrieben (nicht alles in der Sandbox)
**Web** [vorläufig]: `serve 8080`, `on path "/x" do FUNC`, `on path "/user/:id" do FUNC`, `webpage TITLE and BODY`,
`param NAME`, `redirect "/pfad"`, `share "ordner"`, `session_set/get/clear`, `set_cookie`, `cookie`. Seiten ohne HTML: `use ui` (Paket). Datenbank: `db_open`, `sql_run`, `sql_rows`. Anmelden: `use auth`. Sprachen: `use i18n`. Beispiele: `examples\guestbook.alb`, `sights_web.alb`, `notes_web.alb`.
**3D-Fenster** [vorläufig]: `load_level F`, `move`, `turn`, `show_view`, `keypress`, `play`, Variable `fire`. Beispiele: `examples\cube3d.alb`, `fahrenheit451.alb`.
**Raycaster in albus selbst**: `cell`, `start_frame`, `draw_column`, `show_frame` (`lib\raycast.alb`).
**Auto** [vorläufig]: `connect "ip:port"`, `send`, `wait`, `disconnect`, `connect "sim"`. Beispiele: `examples\car\`.
**Scanner**: `read_stdin`, `numbers_of`, `text_of`, `put`, `begin` (`lib\lexer.alb`).

## 12. Alltagswörter, Fehlerhilfe und Tests [vorläufig]
**Wörter**: `fetch`, `run_command`, `append_file`, `file_exists`, `today`, `now`, `timestamp`, `csv_from`, `upper`, `lower`, `trim`, `replace`, `contains`, `run_live` (Programm mit echter Tastatur/Bildschirm, Ergebnis = Endcode), `store_file` (Datei neu schreiben), `part_of`, `parts_in`, `before_of`, `after_of`, `line_of`, `lines_in`, `starts_with`. Beispiele: `examples\shell.alb`, `examples\polyshell.alb`. Nicht in der Sandbox.
```
write upper "hallo" to console              # HALLO
write replace "a-b" and "-" and "+" to console   # a+b
write contains "albus" and "lb" to console  # yes   (yes oder no)
write file_exists "gibt_es_nicht.txt" to console # no
```
`fetch` holt eine Webseite (10 s, höchstens 2 MB), `run_command` startet ein Programm (30 s). Beides habe ich noch nicht in echter Nutzung geprüft.
**Fehlerhilfe**: Tippst du `wrte` statt `write`, sagt albus: "Meintest du 'write'?" – schon vor dem Start.
**Tests**:
    fn double with n:
        return n times 2

    test "doppelt":
        expect double 4 equal 8
`python albus.py --test datei.alb` zeigt dann `ok    doppelt` und `1 Tests, 0 rot`. Ein falsches `expect` zeigt `FAIL  name (Zeile N): erwartet gleich 9, bekam 8`.
Normaler Start überspringt Tests. `python albus.py --test datei.alb` führt sie aus, `--check` prüft nur, `--json` gibt Maschinenlesbares aus.
**Im Editor** (`python tools\diagram.py . --serve`): Das Terminal startet das Programm live, nimmt Eingaben an und hat einen Stopp-Knopf. Fehlerzeilen werden rot markiert, Tests an den Funktionskarten grün/rot.

## 13. Albus in deiner Sprache: `#lang` [vorläufig]
Albus ist einfaches Englisch, deshalb lässt sich jedes Wort 1:1 austauschen. Schreib in die **erste Zeile** `#lang de` (oder `fr`, `es`, `pt`), dann darfst du die Wörter in deiner Sprache schreiben:

    #lang de
    funktion doppelt mit n:
        wenn n kleiner als 2 zurück 1 sonst zufall n mal 2
    schreibe doppelt 5 zu konsole

Vor dem Lauf wird jede Zeile ins Englische übersetzt, der Kern bleibt gleich. Texte in "..." und Kommentare bleiben unverändert. Umlaute dürfen fehlen (`fuer` = `für`); Namen werden zu ASCII (`größe` = `groesse`). Jede Datei hat ihre eigene Sprache. Unbekannte Sprache: klare Fehlermeldung. Es gibt **Deutsch (de)**, **Français (fr)**, **Español (es)** und **Português (pt)**; die Listen stehen in `lang\*.json`, eine neue Sprache ist eine neue Datei. Beispiele: `examples\hallo.de.alb`, `salut.fr.alb`, `hola.es.alb`, `ola.pt.alb`. Eingebaute Funktionen wie `sqrt` bleiben englisch.

## Was noch offen ist
- Die neuen Wörter (`fetch`, `run_command`, `csv_from` ...) und `test`/`expect` gibt es nicht in der Sandbox.
- Ternär mitten im Ausdruck (`write if ...`) und geschachtelte Ternäre.
- `ref` und `for N:` in der Sandbox (`sandbox.html`).
- Deine Schreibweise `a == b ? x : y` gibt es nicht, es gilt `if ... lest chaos ...`.

# albus als Web-Baukasten: Stand und Lücken (2026-12-07, vorläufig)

Ziel: Jede App aus C:\Dev\WebApps soll sich in albus bauen lassen, wie mit NPM: Kern klein, Rest sind Pakete.

## Was es gibt (alles getestet, 231 Tests grün)
| Baustein | Wo | Was |
|---|---|---|
| Paketsystem | `albus.py` (`use`), `pkg.py` | `albus_packages\`, globaler Ordner, `albus.lock` mit sha256, Versionen `^ ~ *`, Konflikt- und Kreis-Erkennung |
| Sicherheit | Kern | `Safe`-Text (kein doppeltes Escapen), `own_path` (keine fremden Adressen), SQL nur mit `?`, `sql_name` |
| Datenbank | Kern `dbx.py` | `db_open`, `sql_run`, `sql_rows` (SQLite, Datei nur im Projektordner) |
| Passwörter | Kern `dbx.py` | `password_hash`, `password_ok`, `random_token` |
| `theme-whatsit` | `registry\` | whatsit-Farben, Dunkelmodus, Handy zuerst |
| `ui` 1.1.0 | `registry\` | `app`, `heading`, `para`, `card`, `tag`, `link`, `form`, `form_start/input/secret/submit/form_end`, `note`, `items`, `done` |
| `auth` | `registry\` | `auth_setup`, `register`, `login`, `logout`, `current_user`, `is_logged_in` |
| `i18n` | `registry\` | `i18n_load`, `language`, `t` (Rückfall en, dann Schlüssel) |
| Werkzeug | `albus.ps1` | `new`, `run`, `pkg`, `test`, `docker` |
| Beispiele | `examples\` | `sights_web.alb`, `notes_web.alb` (Anmelden + private Notizen, ohne HTML) |

## Was noch fehlt (Reihenfolge nach Nutzen)
1. **Namensräume**: alle Namen sind global; große Pakete können sich in die Quere kommen. Vorschlag: Präfix-Regel (`ui_`, `auth_`).
2. **Rollen** (`roles`), **Tabellen/Modal/Toast/Icons** als `ui`-Erweiterungen, **forms** mit Prüfung.
3. **Live-Teile im Browser** (kein Neuladen): ein kleines festes JS-Stück in einem Paket (`live`), das Teile der Seite nachlädt. Ohne das gehen Karten, Chat und Spiele nicht.
4. **Netz und Außenwelt**: `http` (fetch gibt es schon), `mail`, `payments`, `ai`, `maps`, `upload`, `images`.
5. **Betrieb**: `jobs` (Zeitpläne), `cache`, `log`, `config`, `seo`, `a11y`; `albus.ps1 build` und `deploy` (nur vorbereiten, hochladen macht Gilbert).
6. **Registry im Netz** (heute nur Ordner), Pakete als Archiv.
7. **Meilensteine**: A = whatsit komplett ohne HTML-Tags nachbauen; B = Login + Datenbank (Stand: `notes_web.alb` läuft); C = vantage oder eine andere große App.

## Ehrlich
- Die WebApps wurden noch **nicht einzeln durchgesehen**. Welche App heute schon geht und welche was braucht, steht noch nicht fest. Das ist der nächste Schritt (pro App: "geht jetzt" oder "fehlt X").
- Schriften (Fraunces/Inter) sind nicht eingebettet.
- Die Sandbox (Browser-Version von albus) kennt Pakete, Datenbank und Web nicht.

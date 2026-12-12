# Messung 2026-12-04 (albus.py, Python 3.12, Mittel aus 3 Läufen)
Aufruf: `pwsh bench\run.ps1`

| Programm | Inhalt | Zeit |
|---|---|---|
| loop.alb | 200 000 Runden, je 3 Zeilen | 2,45 s (ca. 80 000 Runden/s) |
| calls.alb | 100 000 Funktionsaufrufe mit if | 1,91 s |
| text.alb | 20 000 thing-Zahlen anhängen und lesen | 0,57 s |

Profil von loop.alb: Das Zerlegen mit Regex (`findall` + `fullmatch`) ist nur etwa 15 % der Zeit.
Den Rest frisst das Auswerten Zeile für Zeile (`atom`, `term`, `exec_body`, `exec_line`, `isinstance`).
Schluss: Zerlegte Zeilen zwischenspeichern bringt wenig, ein echter Syntaxbaum (Stufe 3) mehr.

## Nach Stufe 3a (Token-Cache, 2026-12-04)
Jede Zeile wird nur einmal in Wörter zerlegt (Cache in `tokens`), Zahlen-Regex vorkompiliert.

| Test  | vorher | nachher |
|-------|--------|---------|
| loop  | 2,45 s | 0,92 s  |
| calls | 1,91 s | 1,17 s  |
| text  | 0,57 s | 0,23 s  |

171 Tests, Sandbox-Check und Socket-Test grün. Echter Syntaxbaum (Zeilen vorab zu Knoten) wäre der nächste Schritt; die Entscheidung über den C-Kern erst danach.

**Entscheidung 2026-12-04:** Python mit Token-Cache bleibt. Kein Syntaxbaum, kein C/C++-Kern.

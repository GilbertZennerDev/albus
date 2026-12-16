"""Erzeugt albus_overview.html: Mindmap, Funktionskarte, Schichten, Roadmap.

Liest lib\\*.alb und examples\\*.alb selbst, damit die Seite immer zum Code passt.
Aufruf: python overview.py
"""
import glob
import html
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from packages import LIB_DIR  # noqa: E402
from syntax import block_lines, logical_lines, tokens  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape

# status: done = läuft, defined = von Gilbert definiert, noch nicht gebaut, open = Frage offen
BUILTINS = {
    "load": "Datei lesen (liefert buffer)",
    "cinput": "Eingabe, live Taste für Taste",
    "exit": "Programm beenden",
}
KEYWORDS = [
    ("prog NAME:", "Programmblock", "done"),
    ("init TYPE NAME", "Variable anlegen", "done"),
    ("init text X as such", "X bekommt den Inhalt \"X\"", "done"),
    ("... as such as f()", "Wert löst später f() aus", "done"),
    ("fn NAME with a, b:", "Funktion", "done"),
    ("exec NAME", "Funktion aufrufen", "done"),
    ("loop A and B", "endlos wiederholen", "done"),
    ("save VALUE as NAME", "NAME = VALUE", "done"),
    ("save X to \"datei\" / NAME as file [as EXT]", "Datei schreiben, optional mit Endung (as md -> notiz.md)", "done"),
    ("save X to NAME", "Variable setzen (z. B. buffer)", "done"),
    ("up X", "X + 1", "done"),
    ("loop until X equals Y:", "Schleife mit Ende (Block)", "done"),
    ("on key BASIC up count", "auf eine Taste warten, dann Aktion", "done"),
    ("write A lest buffer be B lest chaos", "Antwort wählt den Text (vorläufig)", "done"),
    ("exec NAME \"wert\"", "Funktion mit Wert aufrufen", "done"),
    ("add X to Y [lest be Z]", "hinzufügen, außer Wert = Z", "done"),
    ("write [bigtext] X to console", "ausgeben", "done"),
    ("return [typ from] X", "zurückgeben", "done"),
    ("use NAME", "Bibliothek laden", "done"),
    ("on key K do F", "Taste an Funktion binden", "done"),
    ("add in albus selbst", "fn add value target: set target plus value", "defined"),
    ("compare a and b", "liefert lt / equal / mt", "done"),
    ("if a lt b X lest a mt b Y lest chaos Z", "Bedingungskette, lt / mt / equal", "done"),
    ("first / last / line N of X", "eine Zeile aus einem Text holen (vorläufig)", "done"),
    ("delete last of X", "letzte Zeile löschen (vorläufig)", "done"),
    ("random A and B / number X", "Zufallszahl / Text zu Zahl (vorläufig)", "done"),
]
TYPES = [("text", "done"), ("buffer", "done"), ("cursor", "done"), ("counter (startet bei 0)", "done"),
         ("bigtext (Array aus Zeilen)", "defined"), ("thing (ein Objekt: items ab 0, fields, value; ersetzt bigdata, list, record)", "done")]
OPEN = ["Pfeiltasten bewegen den Cursor", "Einfügen mitten im Text",
        "add in albus selbst schreiben (add läuft schon als Kern)", "thing: text und buffer umstellen",
        "Fehler und Meldungen", "Module über Dateien hinaus", "Rust-Anteil (Ownership)",
        "Compiler (albus -> Rust -> .exe)"]
ROADMAP = [
    ("1", "Interpreter in Python", "done"),
    ("2", "Texteditor läuft", "done"),
    ("2b", "Standardbibliothek (use, on key, save to)", "done"),
    ("3", "Echter Parser mit Zeilennummern", "open"),
    ("4", "Typen und Sicherheitschecks (implizit)", "open"),
    ("5", "Kompilieren (Bytecode, dann Rust -> .exe)", "open"),
    ("6", "Alles in Rust, später albus in albus", "open"),
]
STATUS_TXT = {"done": "läuft", "defined": "definiert, noch nicht gebaut", "open": "offen"}


def parse(path):
    lines = block_lines(logical_lines(open(path, encoding="utf-8").read()))
    info = {"uses": [], "inits": [], "keys": [], "execs": [], "fns": {}}
    i = 0
    while i < len(lines):
        ind, text, _ = lines[i]
        t = tokens(text)
        if text.startswith("fn "):
            params = [x for x in t[2:] if x not in (",", ":", "and")] if t[1:2] == ["with"] else []
            j, body = i + 1, []
            while j < len(lines) and lines[j][0] > ind:
                body.append(lines[j][1])
                j += 1
            info["fns"][t[1]] = (params, body)
            i = j
            continue
        if t[:1] == ["use"]:
            info["uses"].append(t[1])
        elif t[:1] == ["init"]:
            info["inits"].append(text)
        elif t[:2] == ["on", "key"]:
            info["keys"].append((t[2], t[4]))
        elif t[:1] == ["exec"]:
            info["execs"].append(t[1])
        i += 1
    return info


def load_all():
    libs = {os.path.basename(p)[:-4]: parse(p) for p in sorted(glob.glob(os.path.join(LIB_DIR, "*.alb")))}
    examples = {os.path.basename(p): parse(p) for p in sorted(glob.glob(os.path.join(HERE, "examples", "*.alb")))}
    return libs, examples


def calls_of(name, fns, known):
    out = []
    for line in fns[name][1]:
        for tok in tokens(line):
            if tok in known and tok != name and tok not in out:
                out.append(tok)
    return out


def mindmap(libs, examples):
    keymap = [(k, f) for info in libs.values() for k, f in info["keys"]]
    branches = [
        ("Kern (albus.py)", "done", [(f"{k}: {v}", "done") for k, v in BUILTINS.items()]
         + [("implizite Parameter", "done"), ("as such / lest be", "done"), ("Live-Bildschirm", "done")]),
        ("Sprache", "done", [(k, s) for k, _, s in KEYWORDS]),
        ("Typen", "done", TYPES),
        ("Bibliothek lib\\", "done", [
            (f"{n}: " + (", ".join(i["fns"]) or ", ".join(x.split()[2] for x in i["inits"]) or "Tasten"), "done")
            for n, i in libs.items()]),
        ("Tasten", "done", [(f"{k} -> {f}", "done") for k, f in keymap]
         + [("Pfeile: nur Namen", "defined")]),
        ("Beispiele", "done", [(n, "done") for n in examples]),
        ("Noch offen", "open", [(x, "open") for x in OPEN]),
    ]
    row, gap, top = 26, 14, 20
    y, placed = top, []
    for label, st, kids in branches:
        ys = [y + i * row for i in range(len(kids))]
        placed.append((label, st, (ys[0] + ys[-1]) / 2 if ys else y, list(zip(kids, ys))))
        y += len(kids) * row + gap
    height = y + 10
    root_y = height / 2
    parts = []
    bx, lx = 190, 400
    for label, st, by, kids in placed:
        parts.append(f'<path class="edge" d="M110 {root_y} C150 {root_y} 150 {by} {bx} {by}"/>')
        parts.append(f'<g class="node b {st}"><rect x="{bx}" y="{by - 12}" width="170" height="24" rx="12"/>'
                     f'<text x="{bx + 85}" y="{by + 4}" text-anchor="middle">{E(label)}</text></g>')
        for (kl, ks), ky in kids:
            w = int(len(kl) * 7.1 + 20)
            parts.append(f'<path class="edge" d="M{bx + 170} {by} C{bx + 215} {by} {bx + 215} {ky} {lx} {ky}"/>')
            parts.append(f'<g class="node {ks}"><rect x="{lx}" y="{ky - 11}" width="{w}" height="22" rx="6"/>'
                         f'<text x="{lx + 10}" y="{ky + 4}">{E(kl)}</text></g>')
    parts.append(f'<g class="node root"><rect x="10" y="{root_y - 18}" width="100" height="36" rx="18"/>'
                 f'<text x="60" y="{root_y + 5}" text-anchor="middle">albus</text></g>')
    return f'<svg viewBox="0 0 1000 {height}" width="1000" height="{height}" role="img" aria-label="Mindmap">' + "".join(parts) + "</svg>"


def tree(name, fns, known, seen=()):
    if name in BUILTINS:
        return f"<li><b>{E(name)}</b> <span class='dim'>Kern: {E(BUILTINS[name])}</span></li>"
    if name in seen or name not in fns:
        return f"<li>{E(name)}</li>"
    params = fns[name][0]
    sig = f"<span class='dim'>with {E(', '.join(params))}</span>" if params else ""
    kids = "".join(tree(c, fns, known, seen + (name,)) for c in calls_of(name, fns, known))
    return f"<li><b>{E(name)}</b> {sig}" + (f"<ul>{kids}</ul>" if kids else "") + "</li>"


def function_map(libs, examples):
    fns = {n: v for i in libs.values() for n, v in i["fns"].items()}
    known = set(fns) | set(BUILTINS)
    called = {c for n in fns for c in calls_of(n, fns, known)}
    entries = [n for n in fns if n not in called]
    rows = []
    for lib, info in libs.items():
        rows.append(f"<tr><td><b>{E(lib)}</b></td><td>{E(', '.join(info['uses']) or '–')}</td>"
                    f"<td>{'<br>'.join(E(x) for x in info['inits']) or '–'}</td>"
                    f"<td>{'<br>'.join(E(n + (' with ' + ', '.join(p) if p else '')) for n, (p, _) in info['fns'].items()) or '–'}</td>"
                    f"<td>{'<br>'.join(E(f'{k} -> {f}') for k, f in info['keys']) or '–'}</td></tr>")
    tables = ("<table><thead><tr><th>Bibliothek</th><th>benutzt</th><th>legt an</th><th>Funktionen</th><th>Tasten</th></tr></thead><tbody>"
              + "".join(rows) + "</tbody></table>")
    ex = "".join(f"<li><b>{E(n)}</b> <span class='dim'>use {E(', '.join(i['uses']) or '–')} · exec {E(', '.join(i['execs']) or '–')}</span></li>"
                 for n, i in examples.items())
    return (tables, "<ul class='tree'>" + "".join(tree(e, fns, known) for e in entries) + "</ul>", "<ul>" + ex + "</ul>")


def page():
    libs, examples = load_all()
    tables, calltree, ex = function_map(libs, examples)
    legend = "".join(f'<span class="chip {k}">{v}</span>' for k, v in STATUS_TXT.items())
    kw = "".join(f'<tr><td><code>{E(a)}</code></td><td>{E(b)}</td><td><span class="chip {s}">{STATUS_TXT[s]}</span></td></tr>'
                 for a, b, s in KEYWORDS)
    road = "".join(f'<li class="{s}"><b>Stufe {n}</b> {E(t)} <span class="chip {s}">{STATUS_TXT[s] if s != "open" else "offen"}</span></li>'
                   for n, t, s in ROADMAP)
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>albus Übersicht</title>
<style>
:root{{--bg:#faf8f4;--fg:#2a2622;--dim:#7a7068;--card:#fff;--line:#d9d2c8;--done:#3e7d4f;--defined:#b7791f;--open:#8a8178;--acc:#6b4e9b}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1d1b19;--fg:#ece6dd;--dim:#9a9086;--card:#272422;--line:#3d3834;--done:#6fbf86;--defined:#e3a94f;--open:#9a9086;--acc:#b79be0}}}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;padding:16px}}
main{{max-width:1040px;margin:0 auto}} h1{{margin:.2em 0}} h2{{margin:1.6em 0 .4em;border-bottom:1px solid var(--line);padding-bottom:.2em}}
.sub{{color:var(--dim)}} .card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;overflow-x:auto}}
.chip{{display:inline-block;font-size:12px;padding:1px 8px;border-radius:99px;border:1px solid currentColor;margin-right:6px}}
.chip.done,.done .chip{{color:var(--done)}} .chip.defined{{color:var(--defined)}} .chip.open{{color:var(--open)}}
table{{border-collapse:collapse;width:100%;font-size:14px}} th,td{{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
code{{font-family:ui-monospace,Consolas,monospace;font-size:13px}} ul{{padding-left:1.2em}} .tree,.tree ul{{list-style:none;padding-left:1.4em;border-left:2px solid var(--line)}}
.dim{{color:var(--dim);font-size:13px}}
svg{{display:block}} .edge{{fill:none;stroke:var(--line);stroke-width:1.5}}
.node rect{{fill:var(--card);stroke:var(--open);stroke-width:1.5}} .node text{{fill:var(--fg);font:13px system-ui,sans-serif}}
.node.done rect{{stroke:var(--done)}} .node.defined rect{{stroke:var(--defined)}} .node.open rect{{stroke:var(--open);stroke-dasharray:4 3}}
.node.b rect{{fill:var(--bg)}} .node.b text{{font-weight:600}} .node.root rect{{fill:var(--acc);stroke:var(--acc)}} .node.root text{{fill:#fff;font-size:16px;font-weight:700}}
.layers{{display:grid;gap:8px}} .layer{{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:var(--card)}}
.layer b{{color:var(--acc)}} ol.road{{list-style:none;padding:0}} ol.road li{{padding:6px 0;border-bottom:1px solid var(--line)}}
</style></head><body><main>
<h1>albus – Übersicht</h1>
<p class="sub">Erzeugt aus dem Code von <code>lib\\</code> und <code>examples\\</code> ({len(libs)} Bibliotheken, {sum(len(i['fns']) for i in libs.values())} Funktionen). Neu erzeugen: <code>python overview.py</code></p>
<p>{legend}</p>

<h2>Mindmap</h2><div class="card">{mindmap(libs, examples)}</div>

<h2>Die drei Schichten</h2>
<div class="layers">
<div class="layer"><b>Projekt</b> – nur das Besondere. Beispiel: <code>use editor</code> + <code>exec run</code></div>
<div class="layer"><b>Bibliothek lib\\</b> – alles, was immer gleich ist, in albus geschrieben</div>
<div class="layer"><b>Kern albus.py</b> – nur, was nur Python kann: Taste lesen, zeichnen, Datei lesen und schreiben</div>
</div>

<h2>Funktionskarte</h2><div class="card">{tables}</div>

<h2>Wer ruft wen</h2><div class="card">{calltree}</div>

<h2>Beispielprogramme</h2><div class="card">{ex}</div>

<h2>Sprache: alle Schlüsselwörter</h2><div class="card"><table><thead><tr><th>Wort</th><th>Bedeutung</th><th>Stand</th></tr></thead><tbody>{kw}</tbody></table></div>

<h2>Roadmap</h2><div class="card"><ol class="road">{road}</ol></div>
</main></body></html>"""


if __name__ == "__main__":
    out = os.path.join(HERE, "albus_overview.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page())
    print("geschrieben:", out)

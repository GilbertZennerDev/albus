"""Formregeln für `check`: je erstes Wort eine Funktion, die eine Fehlermeldung (oder None) liefert."""
from syntax import STEPS, save_as_index


def rule_for(t, in_test):
    if t[1:2] == ["each"]:
        wrong = len(t) < 5 or t[3] != "in" or (t[-1] == ":" and len(t) < 6)
    else:
        wrong = len(t) < 3 or t[-1] != ":"
    if wrong:
        return "for geht nur als 'for each NAME in WERT:' oder 'for ANZAHL:'"


def rule_step(t, in_test):
    two = t[0] in ("mult", "div")
    if len(t) < (3 if two else 2) or t[1] in ("to", "from"):
        return f"{t[0]} geht nur als '{t[0]} NAME" + (" ZAHL'" if two else " [ZAHL]'")


def rule_test(t, in_test):
    if not (len(t) == 3 and t[1].startswith('"') and t[2] == ":"):
        return 'test geht nur als test "Name":'


def rule_expect(t, in_test):
    if not in_test:
        return 'expect gehört in einen test-Block (test "Name":)'
    if not any(x in ("equal", "lt", "mt") for x in t[2:-1]):
        return "expect geht nur als 'expect X equal Y' (oder lt / mt statt equal)"


def rule_break(t, in_test):
    if len(t) > 1:
        return "break steht allein in einer Zeile"


def rule_write(t, in_test):
    if len(t) < 2:
        return "write braucht etwas zum Ausgeben"


def rule_if(t, in_test):
    """Jeder Zweig (durch `lest` getrennt) braucht Bedingung und Aktion; der letzte Fehler zählt."""
    bad = None
    segs, cur = [], []
    for tok in t[1:] + ["lest"]:
        if tok == "lest":
            segs.append(cur)
            cur = []
        else:
            cur.append(tok)
    for seg in segs:
        if "do" not in seg:
            if not seg:
                bad = "vor der Aktion fehlt die Bedingung"
        elif seg.index("do") == len(seg) - 1:
            bad = "nach 'do' fehlt die Aktion"
        elif seg.index("do") == 0:
            bad = "vor 'do' fehlt die Bedingung"
    return bad


def rule_save(t, in_test):
    if t[2:4] == ["as", "such"] or t[2:5] == ["as", "copy", "of"]:
        return None
    if not ("to" in t or save_as_index(t) > 0):
        return "save braucht 'save WERT as NAME' oder 'save WERT to ZIEL'"
    if len(t) < 4:
        return "save ist unvollständig"


def rule_add(t, in_test):
    if "to" not in t or t.index("to") in (1, len(t) - 1):
        return "add braucht 'add X to Y'"


def rule_set(t, in_test):
    if t[2:3] != ["plus"] or len(t) < 4:
        return "set geht nur als 'set X plus Y'"


def rule_loop(t, in_test):
    if t[1:2] == ["until"] and "equals" not in t:
        return "loop until braucht 'equals' (loop until X equals Y:)"
    if "with" in t and (t.index("with") < 2 or t.index("with") + 1 >= len(t)):
        return "loop braucht 'loop GRENZE with NAME:'"
    if len(t) < 2:
        return "loop braucht mindestens eine Funktion"


def rule_short(t, in_test):
    if len(t) < (3 if t[0] == "init" else 2):
        return f"{t[0]} ist unvollständig"


def rule_on(t, in_test):
    if t[1:2] == ["key"] and len(t) < 4:
        return "on key braucht eine Taste und eine Aktion"
    if t[1:2] == ["path"] and not (len(t) == 5 and t[2].startswith('"') and t[3] == "do"):
        return 'on path geht nur als on path "/pfad" do FUNKTION'


def rule_get(t, in_test):
    if t[2:5] != ["as", "such", "from"] or len(t) < 6:
        return "get geht nur als 'get NAME as such from ORDNER'"


def rule_delete(t, in_test):
    if t[1:3] != ["last", "of"]:
        return "delete geht nur als 'delete last of X'"


RULES = {
    "for": rule_for, "test": rule_test, "expect": rule_expect, "break": rule_break, "write": rule_write, "if": rule_if,
    "save": rule_save, "add": rule_add, "set": rule_set, "loop": rule_loop, "on": rule_on, "get": rule_get,
    "delete": rule_delete, "init": rule_short, "fn": rule_short, "exec": rule_short,
    **{head: rule_step for head in STEPS},
}

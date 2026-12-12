"""albus-Paketmanager [vorläufig]: init, add, remove, list, update, pack, test.

Ein Paket ist ein Ordner mit albus.json (name, version, description, main, dependencies) und main.alb.
Die Registry ist ein Ordner: registry/NAME/VERSION/ (ALBUS_REGISTRY ändert den Ort).
Ein Projekt hat albus.json (dependencies), albus_packages/ (die installierten Pakete) und albus.lock (genaue Versionen + Prüfsummen).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.environ.get("ALBUS_REGISTRY") or os.path.join(HERE, "registry")
NAME_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*")
VERSION_RE = re.compile(r"\d+\.\d+\.\d+")


class PkgError(Exception):
    pass


def parse_version(v):
    if not VERSION_RE.fullmatch(v):
        raise PkgError(f"'{v}' ist keine Version (Form 1.2.3)")
    return tuple(int(x) for x in v.split("."))


def matches(version, want):
    """want: '*', '1.2.3' (genau), '^1.2.3' (gleiche Hauptversion, mindestens), '~1.2.3' (gleiche Nebenversion, mindestens)."""
    want = want.strip()
    if want in ("", "*"):
        return True
    v = parse_version(version)
    if want[0] in "^~":
        low = parse_version(want[1:])
        if v < low:
            return False
        if want[0] == "^":
            return v[0] == low[0] if low[0] else v[:2] == low[:2]
        return v[:2] == low[:2]
    return v == parse_version(want)


def versions_of(name):
    folder = os.path.join(REGISTRY, name)
    if not os.path.isdir(folder):
        return []
    found = [d for d in os.listdir(folder) if VERSION_RE.fullmatch(d) and os.path.isfile(os.path.join(folder, d, "albus.json"))]
    return sorted(found, key=parse_version)


def pick(name, want):
    if not NAME_RE.fullmatch(name):
        raise PkgError(f"'{name}' ist kein Paketname (erlaubt: Buchstaben, Ziffern, _ und -)")
    have = versions_of(name)
    if not have:
        raise PkgError(f"Paket '{name}' gibt es in der Registry nicht ({REGISTRY})")
    good = [v for v in have if matches(v, want)]
    if not good:
        raise PkgError(f"Paket '{name}': keine Version passt zu '{want}' (vorhanden: {', '.join(have)})")
    return good[-1]


def tree_hash(folder):
    h = hashlib.sha256()
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        for f in sorted(files):
            full = os.path.join(root, f)
            h.update(os.path.relpath(full, folder).replace("\\", "/").encode() + b"\0")
            with open(full, "rb") as fh:
                h.update(fh.read() + b"\0")
    return h.hexdigest()


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except ValueError as e:
        raise PkgError(f"{path}: kein gültiges JSON ({e})")


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


class Project:
    def __init__(self, folder):
        self.folder = folder
        self.manifest_path = os.path.join(folder, "albus.json")
        self.lock_path = os.path.join(folder, "albus.lock")
        self.modules = os.path.join(folder, "albus_packages")

    def manifest(self):
        m = read_json(self.manifest_path, None)
        if m is None:
            raise PkgError("hier gibt es kein albus.json (zuerst: albus init)")
        m.setdefault("dependencies", {})
        return m

    def install(self, name, want, lock, chain=()):
        if name in chain:
            raise PkgError("Kreis in den Abhängigkeiten: " + " -> ".join(chain + (name,)))
        version = pick(name, want)
        have = lock.get(name)
        if have and have["version"] != version and not matches(have["version"], want):
            raise PkgError(f"'{name}' ist schon in {have['version']} da, aber '{want}' verlangt etwas anderes (Konflikt)")
        if have and matches(have["version"], want):
            version = have["version"]
        src = os.path.join(REGISTRY, name, version)
        dest = os.path.join(self.modules, name)
        if os.path.isdir(dest):
            shutil.rmtree(dest)
        os.makedirs(self.modules, exist_ok=True)
        shutil.copytree(src, dest)
        lock[name] = {"version": version, "sha256": tree_hash(dest)}
        for dep, dwant in (read_json(os.path.join(dest, "albus.json"), {}).get("dependencies") or {}).items():
            self.install(dep, dwant, lock, chain + (name,))
        return version

    def save_lock(self, lock):
        write_json(self.lock_path, {k: lock[k] for k in sorted(lock)})


def cmd_init(proj, args):
    if os.path.exists(proj.manifest_path):
        raise PkgError("albus.json gibt es schon")
    name = re.sub(r"[^A-Za-z0-9_-]", "-", os.path.basename(proj.folder)) or "app"
    write_json(proj.manifest_path, {"name": name, "version": "0.1.0", "main": "main.alb", "dependencies": {}})
    print(f"albus.json angelegt ({name})")


def cmd_add(proj, args):
    if not args:
        raise PkgError("albus add NAME[@VERSION]   (zum Beispiel: albus add ui@^1.0.0)")
    man, lock = proj.manifest(), read_json(proj.lock_path, {})
    for spec in args:
        name, _, want = spec.partition("@")
        got = proj.install(name, want or "*", lock)
        man["dependencies"][name] = want or "^" + got
        print(f"+ {name} {got}")
    write_json(proj.manifest_path, man)
    proj.save_lock(lock)


def cmd_remove(proj, args):
    man, lock = proj.manifest(), read_json(proj.lock_path, {})
    for name in args:
        if name not in man["dependencies"]:
            raise PkgError(f"'{name}' steht nicht in den dependencies")
        del man["dependencies"][name]
    # alles neu aus den übrigen Abhängigkeiten aufbauen: so bleibt kein Waisenpaket liegen
    if os.path.isdir(proj.modules):
        shutil.rmtree(proj.modules)
    lock = {}
    for name, want in man["dependencies"].items():
        proj.install(name, want, lock)
    write_json(proj.manifest_path, man)
    proj.save_lock(lock)
    print("entfernt: " + ", ".join(args))


def cmd_list(proj, args):
    man, lock = proj.manifest(), read_json(proj.lock_path, {})
    if not lock:
        print("keine Pakete installiert")
    for name in sorted(lock):
        direct = "" if name in man["dependencies"] else "   (Abhängigkeit)"
        print(f"{name} {lock[name]['version']}{direct}")


def cmd_update(proj, args):
    man, lock = proj.manifest(), {}
    if os.path.isdir(proj.modules):
        shutil.rmtree(proj.modules)
    for name, want in man["dependencies"].items():
        print(f"~ {name} {proj.install(name, want, lock)}")
    proj.save_lock(lock)


def cmd_verify(proj, args):
    lock, bad = read_json(proj.lock_path, {}), 0
    for name, info in lock.items():
        folder = os.path.join(proj.modules, name)
        if not os.path.isdir(folder) or tree_hash(folder) != info["sha256"]:
            print(f"FAIL  {name}: verändert oder fehlt")
            bad += 1
    print("alle Pakete stimmen mit albus.lock überein" if not bad else f"{bad} Paket(e) weichen ab (albus update stellt sie wieder her)")
    return 1 if bad else 0


def cmd_pack(proj, args):
    """Das Projekt (ein Paketordner) in die Registry stellen: registry/NAME/VERSION/."""
    man = proj.manifest()
    name, version = man.get("name", ""), man.get("version", "")
    if not NAME_RE.fullmatch(name):
        raise PkgError("albus.json braucht einen gültigen name")
    parse_version(version)
    if not os.path.isfile(os.path.join(proj.folder, man.get("main", "main.alb"))):
        raise PkgError(f"die Einstiegsdatei {man.get('main', 'main.alb')} fehlt")
    dest = os.path.join(REGISTRY, name, version)
    if os.path.exists(dest):
        raise PkgError(f"{name} {version} gibt es schon in der Registry (Version erhöhen; veröffentlichte Versionen ändern sich nie)")
    shutil.copytree(proj.folder, dest, ignore=shutil.ignore_patterns("albus_packages", "albus.lock", "__pycache__", "tests"))
    print(f"veröffentlicht: {name} {version} -> {dest}")


def cmd_test(proj, args):
    """Alle Testdateien (tests\\*.alb, sonst main.alb) mit albus.py --test ausführen."""
    files = sorted(os.path.join(proj.folder, "tests", f) for f in os.listdir(os.path.join(proj.folder, "tests")) if f.endswith(".alb")) \
        if os.path.isdir(os.path.join(proj.folder, "tests")) else [os.path.join(proj.folder, "main.alb")]
    code = 0
    for f in files:
        r = subprocess.run([sys.executable, os.path.join(HERE, "albus.py"), "--test", f], cwd=proj.folder)
        code = code or r.returncode
    return code


def cmd_search(proj, args):
    q = (args[0] if args else "").lower()
    for name in sorted(os.listdir(REGISTRY)) if os.path.isdir(REGISTRY) else []:
        have = versions_of(name)
        if have and q in name.lower():
            desc = read_json(os.path.join(REGISTRY, name, have[-1], "albus.json"), {}).get("description", "")
            print(f"{name} {have[-1]}  {desc}")


COMMANDS = {"init": cmd_init, "add": cmd_add, "remove": cmd_remove, "list": cmd_list, "update": cmd_update,
            "verify": cmd_verify, "pack": cmd_pack, "test": cmd_test, "search": cmd_search}


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if not argv or argv[0] not in COMMANDS:
        sys.exit("Aufruf: python pkg.py " + "|".join(COMMANDS) + " [...]")
    try:
        code = COMMANDS[argv[0]](Project(os.getcwd()), argv[1:])
    except PkgError as e:
        sys.exit(f"albus: {e}")
    sys.exit(code or 0)


if __name__ == "__main__":
    main(sys.argv[1:])

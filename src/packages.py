"""Paketsuche für `use NAME`: albus_packages, globales Paketverzeichnis, lib. [vorläufig]"""
import json
import os


LIB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib")
PACKAGES_HOME = os.environ.get("ALBUS_PACKAGES") or os.path.join(os.path.expanduser("~"), ".albus", "packages")


def package_main(folder):
    """Die Einstiegsdatei eines Paketordners: `main` aus albus.json, sonst main.alb (muss im Paketordner liegen)."""
    main = "main.alb"
    try:
        with open(os.path.join(folder, "albus.json"), encoding="utf-8") as f:
            main = str(json.load(f).get("main", main))
    except (OSError, ValueError, AttributeError):
        pass
    path = os.path.realpath(os.path.join(folder, main))
    inside = os.path.normcase(path).startswith(os.path.normcase(os.path.realpath(folder)) + os.sep)
    return path if inside and os.path.isfile(path) else None


def find_package(name, base):
    """`use NAME`: erst albus_packages\\NAME ab dem Ordner der Datei nach oben, dann das globale Paketverzeichnis,
    dann lib\\NAME.alb. Gibt (Datei, Basisordner, Anzeigename, Schlüssel) oder None."""
    roots, d = [], os.path.realpath(base)
    while True:
        roots.append((os.path.join(d, "albus_packages"), "albus_packages"))
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    roots.append((PACKAGES_HOME, "Pakete"))
    for root, label in roots:
        folder = os.path.join(root, name)
        main = package_main(folder) if os.path.isdir(folder) else None
        if main:
            return main, os.path.dirname(main), f"{label}\\{name}\\{os.path.basename(main)}", ("pkg", os.path.normcase(main))
        single = os.path.join(root, name + ".alb")
        if os.path.isfile(single):
            real = os.path.realpath(single)
            return real, os.path.dirname(real), f"{label}\\{name}.alb", ("pkg", os.path.normcase(real))
    lib = os.path.join(LIB_DIR, name + ".alb")
    if os.path.isfile(lib):
        return lib, LIB_DIR, f"lib\\{name}.alb", ("lib", name)

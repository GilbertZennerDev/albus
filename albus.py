"""albus – Interpreter (Stufe 2).

Kann: prog, init (as such / as f()), fn (mit Parametern), Aufrufe ohne Klammern
(auch verschachtelt), write [bigtext] X to console, return [typ from] X,
save VALUE as NAME, add X to Y [lest be Z], loop A and B, exec F, load, cinput,
#-Kommentare. Alles klein geschrieben.
Aufruf: python albus.py datei.alb   (oder --check, --test, --translate LANG)
Die Arbeit machen: cli.py (Argumente), interpreter.py (class Albus), syntax.py, values.py, packages.py, screenmixin.py, webmixin.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from cli import main  # noqa: E402


if __name__ == "__main__":
    main(sys.argv[1:])

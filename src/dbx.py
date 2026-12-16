"""Datenbank und Passwörter für albus [vorläufig]: nur Python-Standardbibliothek (sqlite3, hashlib, secrets).
Fehler sind ValueError mit deutschem Text; albus.py macht daraus AlbusError mit Zeile."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3

NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,62}")
ITERATIONS = 200_000


def identifier(name):
    """Tabellen- und Spaltennamen dürfen nie aus Fremdtext in SQL wandern: nur einfache Namen."""
    name = str(name)
    if not NAME_RE.fullmatch(name):
        raise ValueError(f"'{name}' ist kein Name für eine Tabelle oder Spalte (erlaubt: Buchstaben, Ziffern, _; nicht mit Ziffer beginnen)")
    return name


class Database:
    def __init__(self, path, base):
        path = str(path)
        if path != ":memory:":
            full = os.path.realpath(os.path.join(base, path))
            root = os.path.realpath(base)
            if os.path.commonpath([full, root]) != root:
                raise ValueError(f"die Datenbank '{path}' liegt nicht im Projektordner")
            path = full
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")

    @staticmethod
    def args(values):
        if values in ("", None):
            return []
        if isinstance(values, (list, tuple)):
            return [str(v) if not isinstance(v, (int, float)) else v for v in values]
        return [values if isinstance(values, (int, float)) else str(values)]

    def run(self, sql, values):
        try:
            cur = self.conn.execute(str(sql), self.args(values))
            self.conn.commit()
        except sqlite3.Error as e:
            raise ValueError(f"Datenbank: {e}")
        return cur.lastrowid if cur.lastrowid else cur.rowcount

    def rows(self, sql, values):
        try:
            cur = self.conn.execute(str(sql), self.args(values))
            found = [dict(r) for r in cur.fetchall()]
            self.conn.commit()
        except sqlite3.Error as e:
            raise ValueError(f"Datenbank: {e}")
        return found


def password_hash(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode(), salt, ITERATIONS)
    return f"pbkdf2${ITERATIONS}${salt.hex()}${digest.hex()}"


def password_ok(password, stored):
    try:
        kind, rounds, salt, digest = str(stored).split("$")
        if kind != "pbkdf2":
            return False
        got = hashlib.pbkdf2_hmac("sha256", str(password).encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(got.hex(), digest)
    except ValueError:
        return False


def token():
    return secrets.token_urlsafe(24)

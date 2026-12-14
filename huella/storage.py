"""Guardado local en SQLite. Guardo sesiones (inicio, fin, app), no una fila cada dos segundos."""

import sqlite3

from huella import settings

ESQUEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id        INTEGER PRIMARY KEY,
  app       TEXT NOT NULL,               -- "chrome.exe"
  title     TEXT,                        -- NULL salvo que se active guardar títulos
  category  TEXT,
  start_ts  INTEGER NOT NULL,            -- Unix, segundos
  end_ts    INTEGER NOT NULL,
  idle      INTEGER NOT NULL DEFAULT 0   -- 1 = inactivo
);
CREATE INDEX IF NOT EXISTS idx_sessions_start ON sessions(start_ts);
"""


def conectar(ruta=None):
    """Abre la base de datos y la crea si no existe. Con ":memory:" no toca el disco."""
    if ruta is None:
        ruta = settings.RUTA_DB
        ruta.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ruta, timeout=5)
    conn.execute("PRAGMA secure_delete = ON")  # al borrar, machaca los datos en el archivo
    conn.executescript(ESQUEMA)
    return conn


def abrir_sesion(conn, app, titulo, categoria, inicio, idle=False, fin=None):
    with conn:
        return conn.execute(
            "INSERT INTO sessions (app, title, category, start_ts, end_ts, idle) VALUES (?, ?, ?, ?, ?, ?)",
            (app, titulo, categoria, int(inicio), int(inicio if fin is None else fin), int(idle)),
        ).lastrowid


def poner_fin(conn, id_sesion, fin):
    """Actualiza el final. Devuelve False si la sesión ya no está (se han borrado los datos)."""
    with conn:
        return conn.execute("UPDATE sessions SET end_ts = ? WHERE id = ?", (int(fin), id_sesion)).rowcount > 0


def quitar_sesion(conn, id_sesion):
    with conn:
        conn.execute("DELETE FROM sessions WHERE id = ?", (id_sesion,))


def leer_sesiones(conn, desde, hasta):
    """Sesiones que tocan ese periodo: (app, categoría, inicio, fin, idle)."""
    return conn.execute(
        "SELECT app, category, start_ts, end_ts, idle FROM sessions "
        "WHERE end_ts > ? AND start_ts < ? ORDER BY start_ts",
        (int(desde), int(hasta)),
    ).fetchall()


def primer_inicio(conn):
    """Inicio de la primera sesión guardada, o None si no hay ninguna."""
    return conn.execute("SELECT MIN(start_ts) FROM sessions").fetchone()[0]


def apps_registradas(conn):
    return [app for (app,) in conn.execute("SELECT DISTINCT app FROM sessions ORDER BY app COLLATE NOCASE")]


def recategorizar(conn, categoria_de):
    """Aplica las categorías actuales a lo ya guardado, por si ha cambiado categories.json."""
    cambios = [
        (categoria_de(app), app)
        for app, categoria in conn.execute("SELECT DISTINCT app, category FROM sessions")
        if categoria_de(app) != categoria
    ]
    if cambios:
        with conn:
            conn.executemany("UPDATE sessions SET category = ? WHERE app = ?", cambios)

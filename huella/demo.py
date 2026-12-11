"""Un mes de uso inventado, para enseñar el panel sin mostrar datos reales."""

import random
from datetime import datetime, timedelta

from huella import storage
from huella.dia import medianoche

# (app, peso, minutos seguidos)
APPS = [
    ("Code.exe", 30, (12, 45)), ("chrome.exe", 26, (5, 25)), ("WindowsTerminal.exe", 9, (2, 9)),
    ("Resolve.exe", 8, (20, 50)), ("WhatsApp.exe", 12, (1, 7)), ("notion.exe", 8, (4, 18)),
    ("Spotify.exe", 4, (1, 4)), ("explorer.exe", 5, (1, 3)), ("ms-teams.exe", 5, (8, 30)),
]
# (desde, hasta) de cada rato de ordenador. El fin de semana, menos.
LABORABLE = [(9.0, 13.8), (15.3, 19.0), (21.3, 22.9)]
FIN_DE_SEMANA = [(11.5, 13.5), (18.0, 20.5)]


def momento_ejemplo(hoy):
    """Un jueves por la tarde: así el ejemplo siempre enseña una semana a medias."""
    jueves = hoy - timedelta(days=(hoy.weekday() - 3) % 7)
    return datetime(jueves.year, jueves.month, jueves.day, 18, 30)


def crear(conn, categoria_de, ahora, dias=35):
    azar = random.Random(76)
    limite = ahora.timestamp()
    filas = []
    for atras in range(dias - 1, -1, -1):
        dia = ahora.date() - timedelta(days=atras)
        for desde, hasta in (LABORABLE if dia.weekday() < 5 else FIN_DE_SEMANA):
            if azar.random() < (0.08 if dia.weekday() < 5 else 0.35):
                continue
            t = medianoche(dia) + (desde + azar.uniform(-0.5, 0.5)) * 3600
            fin = medianoche(dia) + (hasta + azar.uniform(-0.6, 0.6)) * 3600
            while t < min(fin, limite):
                app, _, minutos = azar.choices(APPS, [a[1] for a in APPS])[0]
                dura, inactivo = azar.uniform(*minutos) * 60, azar.random() < 0.1
                if inactivo:
                    dura = azar.uniform(3, 14) * 60
                hasta_t = min(t + dura, fin, limite)
                filas.append((app, None, categoria_de(app), int(t), int(hasta_t), int(inactivo)))
                t = hasta_t
    with conn:
        conn.executemany(
            "INSERT INTO sessions (app, title, category, start_ts, end_ts, idle) VALUES (?, ?, ?, ?, ?, ?)", filas)
    return conn


def conexion(categoria_de, ahora):
    """Base de datos en memoria con el ejemplo. No toca la de verdad."""
    return crear(storage.conectar(":memory:"), categoria_de, ahora)

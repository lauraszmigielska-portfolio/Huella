"""El resumen del escritorio: de dónde saca los datos y que se dibuja siempre."""

import time
from datetime import datetime

from huella import branding, dia, storage, widget

TEMA = branding.get_theme()


def hora(d, h, m=0):
    return int(datetime(2026, 3, d, h, m).timestamp())


def test_resumen_de_hoy():
    total, apps = dia.resumen([
        ("a.exe", "Otros", hora(1, 23), hora(2, 1), 0),      # solo cuenta lo de hoy
        ("b.exe", "Otros", hora(2, 9), hora(2, 11), 0),
        ("b.exe", "Otros", hora(2, 11), hora(2, 12), 1),     # inactivo
        ("a.exe", "Otros", hora(2, 12), hora(2, 12, 30), 0),
    ], datetime(2026, 3, 2, 15))
    assert (total, apps) == (12600, [("b.exe", 7200), ("a.exe", 5400)])


def test_lee_y_dibuja():
    conn = storage.conectar()
    storage.abrir_sesion(conn, "Code.exe", None, None, time.time() - 1, fin=time.time())
    conn.close()
    datos = widget.leer(TEMA, "")
    assert datos.apps[0][0] == "VS Code"
    for escala in (1, 1.5):
        imagen = widget.dibujar(datos, TEMA, escala)
        assert imagen.size == (round(widget.ANCHO * escala), round(widget.ALTO * escala))
        assert imagen.getpixel((0, 0))[3] == 0  # esquina transparente


def test_sin_datos_ni_marca(tmp_path, monkeypatch):
    monkeypatch.setattr(branding, "MARCA", tmp_path)
    vacio = widget.leer(branding.POR_DEFECTO, "registro parado")
    assert vacio.total == 0 and vacio.apps == ()
    widget.dibujar(vacio, branding.POR_DEFECTO)


def test_fuera_de_las_pantallas():
    assert widget.posicion_valida(0, 0, 10, 10)
    assert not widget.posicion_valida(90000, 90000, 10, 10)

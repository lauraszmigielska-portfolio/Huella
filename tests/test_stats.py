"""Las cuentas, con sesiones inventadas."""

from datetime import date, datetime

import pytest

from huella import dia, stats, storage
from huella.categories import Categorias, nombre_visible

LUNES = date(2026, 3, 2)


def ts(dia, hora, minuto=0):
    return int(datetime(2026, 3, dia, hora, minuto).timestamp())


def trozos(*sesiones):
    return stats.trocear(sesiones, ts(1, 0), ts(31, 0))


def test_suma_por_app_y_categoria_sin_contar_lo_inactivo():
    t = trozos(
        ("code.exe", "Programar", ts(2, 9), ts(2, 9, 30), 0),
        ("code.exe", "Programar", ts(2, 9, 30), ts(2, 10), 0),
        ("cmd.exe", "Programar", ts(2, 10), ts(2, 10, 10), 0),
        ("chrome.exe", "Navegar", ts(2, 10, 10), ts(2, 10, 30), 0),
        ("chrome.exe", "Navegar", ts(2, 10, 30), ts(2, 12), 1),
    )
    assert stats.por_app(t).to_dict() == {"code.exe": 3600, "chrome.exe": 1200, "cmd.exe": 600}
    assert stats.por_categoria(t).to_dict() == {"Programar": 4200, "Navegar": 1200}
    assert (stats.total_activo(t), stats.total_inactivo(t)) == (5400, 5400)


def test_la_medianoche_reparte_entre_dos_dias():
    dias = stats.por_dia(trozos(("a.exe", "Otros", ts(2, 23, 30), ts(3, 0, 45), 0)), LUNES)
    assert dias.tolist() == [1800, 2700, 0, 0, 0, 0, 0]


def test_recorta_lo_que_queda_fuera_del_periodo():
    t = stats.trocear([("a.exe", "Otros", ts(1, 23), ts(2, 1), 0)], ts(2, 0), ts(3, 0))
    assert stats.total_activo(t) == 3600


def test_media_por_hora_cuenta_los_dias_sin_uso():
    ahora = datetime(2026, 3, 10, 12)  # martes: han pasado dos lunes
    tabla = stats.por_dia_y_hora(trozos(("a.exe", "Otros", ts(2, 9), ts(2, 9, 40), 0)), ahora)
    assert tabla.loc[0, 9] == pytest.approx(20)
    assert stats.hora_fuerte(tabla) == (0, 9)


def test_huella_del_dia():
    huella = dia.huella_del_dia([
        ("a.exe", "Navegar", ts(1, 23, 50), ts(2, 0, 5), 0),    # empezó ayer
        ("b.exe", "Programar", ts(2, 0, 5), ts(2, 0, 15), 0),
        ("b.exe", "Programar", ts(2, 9), ts(2, 10), 1),         # inactivo: no deja huella
    ], datetime(2026, 3, 2, 12))
    assert len(huella) == 96
    assert huella[0] == ("Programar", 1)
    assert all(cuarto == (None, 0) for cuarto in huella[1:])


def test_sin_datos():
    vacio = trozos()
    assert stats.total_activo(vacio) == 0
    assert stats.por_app(vacio).empty
    assert stats.por_dia(vacio, LUNES).sum() == 0
    assert stats.hora_fuerte(stats.por_dia_y_hora(vacio, datetime(2026, 3, 2))) is None


@pytest.mark.parametrize("segundos, texto", [
    (0, "0 s"), (59, "59 s"), (60, "1 min"), (3600, "1 h"), (20520, "5 h 42 min")])
def test_duracion(segundos, texto):
    assert dia.duracion(segundos) == texto


def test_cambiar_las_categorias_vale_para_lo_ya_guardado(conn):
    storage.abrir_sesion(conn, "Figma.exe", None, "Otros", ts(2, 9), fin=ts(2, 10))
    storage.recategorizar(conn, Categorias({"Diseño": ["figma.exe"]}).de)
    assert storage.leer_sesiones(conn, ts(2, 0), ts(3, 0))[0][1] == "Diseño"


def test_nombre_visible():
    assert [nombre_visible(a) for a in ("Code.exe", "spotify.exe", "raro")] == ["VS Code", "Spotify", "Raro"]

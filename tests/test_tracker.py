"""La lógica de sesiones: qué se abre, qué se cierra y qué no se guarda."""

import json
import threading
import time

import pytest

from huella import privacy, settings, storage, tracker, winapi
from huella.categories import Categorias
from huella.settings import Ajustes
from huella.tracker import Registrador
from huella.winapi import Ventana

T0 = 1_700_000_000
CODE, CHROME = Ventana("Code.exe", "secreto.py"), Ventana("chrome.exe", "Mi banco")


class Simulador:
    """Hace pasar el tiempo de dos en dos segundos, como el registro de verdad."""

    def __init__(self, conn):
        self.conn, self.t, self.sin_input = conn, T0, 0
        self.registrador = Registrador(conn, Categorias({"Programar": ["code.exe"]}))

    def pasa(self, segundos, ventana, ajustes=Ajustes(), quieta=False):
        for _ in range(segundos // 2):
            self.registrador.mirar(self.t, ventana, self.sin_input, ajustes)
            self.t += 2
            self.sin_input = self.sin_input + 2 if quieta else 0
        return self

    def cerrar(self):
        self.registrador.cerrar(self.t)
        return self.filas()

    def filas(self):
        return [(app, inicio - T0, fin - T0, idle) for app, inicio, fin, idle in self.conn.execute(
            "SELECT app, start_ts, end_ts, idle FROM sessions ORDER BY start_ts")]


@pytest.fixture
def sim(conn):
    return Simulador(conn)


def test_una_pelicula_cuenta_como_uso():
    sonando = {"vlc.exe": True}
    actividad = tracker.Actividad(lambda app: sonando.get(app, False))
    vlc = Ventana("vlc.exe", "")
    assert actividad.segundos(T0, vlc, 10) == 10            # sin mirar el sonido todavía
    assert actividad.segundos(T0 + 3600, vlc, 3600) == 0     # una hora sin tocar nada, con la peli sonando
    sonando["vlc.exe"] = False                               # se acaba la peli
    assert actividad.segundos(T0 + 3700, vlc, 3700) == 100   # cuenta desde que dejó de sonar
    assert actividad.segundos(T0 + 3710, vlc, 5) == 5        # vuelve a tocar algo


def test_el_sonido_de_otra_app_no_cuenta():
    actividad = tracker.Actividad(lambda app: app == "spotify.exe")
    assert actividad.segundos(T0, CHROME, 600) == 600


def test_sin_tocar_nada_y_con_peli_no_queda_inactiva(sim):
    actividad = tracker.Actividad(lambda app: True)
    for _ in range(300):
        sim.registrador.mirar(sim.t, CODE, actividad.segundos(sim.t, CODE, sim.t - T0), Ajustes())
        sim.t += 2
    assert sim.cerrar() == [("Code.exe", 0, 600, 0)]


def test_cambio_de_app_a_los_30_segundos(sim):
    sim.pasa(30, CODE).pasa(10, CHROME)
    assert sim.cerrar() == [("Code.exe", 0, 30, 0), ("chrome.exe", 30, 40, 0)]


def test_la_inactividad_empieza_al_soltar_el_teclado(sim):
    sim.pasa(60, CODE).pasa(300, CODE, quieta=True).pasa(20, CODE)
    filas = sim.cerrar()
    assert [f[3] for f in filas] == [0, 1, 0]
    assert filas[0][2] == filas[1][1] == 60   # no a los 180, que es cuando se llega al umbral
    assert filas[1][2] == filas[2][1]         # y sin huecos


def test_por_debajo_del_umbral_sigue_activa(sim):
    sim.pasa(60, CODE).pasa(100, CODE, quieta=True).pasa(20, CODE)
    assert sim.cerrar() == [("Code.exe", 0, 180, 0)]


def test_app_excluida_no_deja_rastro(sim):
    ajustes = Ajustes(excluidas=["CHROME.EXE"], guardar_titulos=True)
    sim.pasa(20, CODE, ajustes).pasa(20, CHROME, ajustes).pasa(20, CODE, ajustes)
    assert sim.cerrar() == [("Code.exe", 0, 20, 0), ("Code.exe", 40, 60, 0)]


def test_titulos_solo_si_se_pide(sim):
    sim.pasa(10, CODE).pasa(10, CHROME, Ajustes(guardar_titulos=True))
    assert [t for (t,) in sim.conn.execute("SELECT title FROM sessions ORDER BY id")] == [None, "Mi banco"]


def test_pausar_guarda_lo_que_habia_y_para(sim):
    sim.pasa(20, CODE).pasa(60, CODE, Ajustes(pausado=True)).pasa(10, CODE)
    assert sim.cerrar() == [("Code.exe", 0, 20, 0), ("Code.exe", 80, 90, 0)]


def test_el_pc_suspendido_no_cuenta(sim):
    sim.pasa(20, CODE)
    sim.t += 8 * 3600
    sim.pasa(20, CODE)
    assert sim.cerrar() == [("Code.exe", 0, 18, 0), ("Code.exe", 28820, 28840, 0)]


def test_un_apagon_pierde_como_mucho_15_segundos(sim):
    sim.pasa(100, CODE)
    assert sim.filas()[0][2] >= 100 - 2 - tracker.GUARDAR_CADA


def test_borrar_con_el_registro_en_marcha(sim):
    sim.pasa(100, CODE)
    privacy.borrar_todo(sim.conn)
    sim.pasa(60, CODE)
    filas = sim.cerrar()
    assert len(filas) == 1 and filas[0][1] >= 100 and filas[0][2] == 160


def test_guarda_la_categoria(sim):
    sim.pasa(10, CODE).pasa(10, CHROME)
    assert dict(sim.conn.execute("SELECT app, category FROM sessions")) == {
        "Code.exe": "Programar", "chrome.exe": "Otros"}


def test_ajustes_rotos_no_pierden_las_exclusiones():
    settings.guardar_ajustes(Ajustes(excluidas=["banco.exe"]))
    vivos = settings.AjustesVivos()
    settings.RUTA_AJUSTES.write_text('{"excluidas": [', "utf-8")
    assert vivos.actuales().excluidas == ["banco.exe"]
    with pytest.raises(settings.ErrorAjustes):
        settings.leer_ajustes()


def test_ajustes_incompletos_usan_los_de_por_defecto():
    settings.RUTA_AJUSTES.parent.mkdir(parents=True)
    settings.RUTA_AJUSTES.write_text(json.dumps({"intervalo_s": 5}), "utf-8")
    assert settings.leer_ajustes() == Ajustes(intervalo_s=5)


def test_registro_de_verdad_arranca_guarda_y_para(monkeypatch):
    monkeypatch.setattr(winapi, "ventana_activa", lambda: CODE)
    monkeypatch.setattr(winapi, "segundos_sin_input", lambda: 0)
    settings.guardar_ajustes(Ajustes(intervalo_s=1))
    hilo = threading.Thread(target=tracker.registrar)
    hilo.start()
    time.sleep(2.5)
    assert winapi.registro_en_marcha()
    assert winapi.reservar(winapi.NOMBRE_REGISTRO) is None  # no puede haber dos
    assert winapi.pedir_parar()
    hilo.join(5)
    assert not hilo.is_alive()
    (app, _, inicio, fin, _), = storage.leer_sesiones(storage.conectar(), 0, 9e9)
    assert app == "Code.exe" and 2 <= fin - inicio <= 4

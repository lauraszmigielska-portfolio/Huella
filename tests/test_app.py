"""Abro el panel sin navegador y compruebo que las pantallas y los botones funcionan."""

import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

from huella import settings, storage

APP = str(Path(__file__).parent.parent / "app.py")


def abrir():
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    return app


def pulsar(app, texto):
    next(b for b in app.button if b.label == texto).click().run()
    assert not app.exception


def html(app):
    return " ".join(h.proto.body for h in app.get("html"))


def guardar_sesion(app="Code.exe"):
    conn = storage.conectar()
    storage.abrir_sesion(conn, app, None, None, time.time() - 30, fin=time.time())
    conn.close()


def test_sin_datos():
    assert "Aún no hay <em>datos</em>" in html(abrir())


def test_datos_de_ejemplo_y_volver():
    app = abrir()
    pulsar(app, "Ver con datos de ejemplo")
    texto = html(app)
    assert "datos de ejemplo, inventados" in texto and "VS Code" in texto
    assert all(t in texto for t in ("Tu día de", "Tu <em>semana", "Tus horas"))
    pulsar(app, "Volver a mis datos")
    assert "Aún no hay <em>datos</em>" in html(app)


def test_con_datos_de_verdad():
    guardar_sesion("mi_app.exe")
    app = abrir()
    assert "Mi_app" in html(app)
    pulsar(app, "Ver con datos de ejemplo")  # para capturas: nada real a la vista
    assert "Mi_app" not in html(app)


def test_ver_dias_anteriores():
    conn = storage.conectar()
    hace_dos_dias = time.time() - 2 * 86400
    storage.abrir_sesion(conn, "antiguo.exe", None, None, hace_dos_dias, fin=hace_dos_dias + 600)
    storage.abrir_sesion(conn, "Code.exe", None, None, time.time() - 30, fin=time.time())
    conn.close()
    app = abrir()
    assert "Tu día de <em>hoy</em>" in html(app) and "Antiguo" not in html(app)
    next(b for b in app.button if b.key == "dia_antes").click().run()
    next(b for b in app.button if b.key == "dia_antes").click().run()
    assert not app.exception
    texto = html(app)
    assert "Antiguo" in texto and "10 min" in texto and "Tu día de" not in texto
    assert next(b for b in app.button if b.key == "dia_antes").disabled  # no hay nada antes
    pulsar(app, "Volver a hoy")
    assert "Tu día de <em>hoy</em>" in html(app)


def test_guardar_ajustes():
    app = abrir()
    app.number_input[0].set_value(300)
    app.multiselect[0].set_value(["banco"])
    pulsar(app, "Guardar ajustes")
    ajustes = settings.leer_ajustes()
    assert (ajustes.umbral_inactividad_s, ajustes.excluidas) == (300, ["banco.exe"])


def test_el_widget_se_pone_y_se_quita(carpeta):
    app = abrir()
    for poner in (False, True):
        next(t for t in app.toggle if "escritorio" in t.label).set_value(poner)
        pulsar(app, "Guardar ajustes")
        assert settings.leer_ajustes().widget is poner
        assert (carpeta / "lanzados.txt").exists() is poner
    assert (carpeta / "lanzados.txt").read_text() == "huella.widget"


def test_borrar_todo():
    guardar_sesion("rastro_unico.exe")
    app = abrir()
    pulsar(app, "Sí, borrar todo")
    assert "Aún no hay <em>datos</em>" in html(app)
    assert b"rastro_unico" not in settings.RUTA_DB.read_bytes()


def test_ajustes_rotos_se_explican():
    settings.RUTA_AJUSTES.parent.mkdir(parents=True)
    settings.RUTA_AJUSTES.write_text("{", "utf-8")
    assert "settings.json" in abrir().error[0].value

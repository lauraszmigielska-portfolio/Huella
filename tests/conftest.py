"""Las pruebas no tocan ni los ajustes ni los datos de verdad."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from huella import procesos, settings, storage, winapi  # noqa: E402


@pytest.fixture(autouse=True)
def carpeta(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "RUTA_AJUSTES", tmp_path / "config" / "settings.json")
    monkeypatch.setattr(settings, "RUTA_DB", tmp_path / "data" / "huella.db")
    monkeypatch.setattr(settings, "RUTA_LOG", tmp_path / "data" / "registro.log")
    # Otros nombres: si el registro de verdad está en marcha, las pruebas ni lo ven ni lo paran.
    monkeypatch.setattr(winapi, "NOMBRE_REGISTRO", "Local\\HuellaPruebaRegistro")
    monkeypatch.setattr(winapi, "NOMBRE_PARAR", "Local\\HuellaPruebaParar")
    monkeypatch.setattr(winapi, "NOMBRE_WIDGET", "Local\\HuellaPruebaWidget")
    monkeypatch.setattr(settings, "RUTA_WIDGET", tmp_path / "data" / "widget.json")
    # En vez de arrancar procesos de verdad, apunto cuáles se han pedido.
    monkeypatch.setattr(procesos, "lanzar", (tmp_path / "lanzados.txt").write_text)
    return tmp_path


@pytest.fixture
def conn():
    conexion = storage.conectar(":memory:")
    yield conexion
    conexion.close()

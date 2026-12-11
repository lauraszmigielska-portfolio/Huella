"""Rutas y ajustes. Los ajustes están en config/settings.json y se pueden cambiar desde el panel."""

import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

RAIZ = Path(__file__).parent.parent
RUTA_AJUSTES = RAIZ / "config" / "settings.json"
RUTA_CATEGORIAS = RAIZ / "config" / "categories.json"
RUTA_DB = RAIZ / "data" / "huella.db"
RUTA_WIDGET = RAIZ / "data" / "widget.json"  # dónde se dejó en el escritorio
RUTA_LOG = RAIZ / "data" / "registro.log"


class ErrorAjustes(Exception):
    """El archivo de ajustes existe, pero no se entiende."""


@dataclass(frozen=True)
class Ajustes:
    intervalo_s: int = 2
    umbral_inactividad_s: int = 120
    guardar_titulos: bool = False
    pausado: bool = False
    widget: bool = True
    excluidas: list = field(default_factory=lambda: [
        "1password.exe", "bitwarden.exe", "keepass.exe", "keepassxc.exe",
    ])

    def excluye(self, app):
        return app.lower() in {e.lower() for e in self.excluidas}


def leer_ajustes():
    """Lee los ajustes. Si falta el archivo o una clave, usa el valor por defecto.

    Si el archivo está roto da error en vez de usar los valores por defecto: con ellos
    se perdería la lista de apps excluidas y se registraría justo lo que no se quería.
    """
    try:
        datos = json.loads(RUTA_AJUSTES.read_text("utf-8-sig"))
    except FileNotFoundError:
        return Ajustes()
    except (ValueError, OSError) as error:
        raise ErrorAjustes(f"No puedo leer {RUTA_AJUSTES.name}: {error}") from error
    if not isinstance(datos, dict):
        raise ErrorAjustes(f"{RUTA_AJUSTES.name} tiene que ser un objeto JSON, entre llaves.")

    ajustes = Ajustes(**{c.name: datos[c.name] for c in fields(Ajustes) if c.name in datos})
    for nombre in ("intervalo_s", "umbral_inactividad_s"):
        valor = getattr(ajustes, nombre)
        if type(valor) not in (int, float) or valor < 1:
            raise ErrorAjustes(f"«{nombre}» tiene que ser un número de segundos, 1 o más.")
    for nombre in ("guardar_titulos", "pausado", "widget"):
        if not isinstance(getattr(ajustes, nombre), bool):
            raise ErrorAjustes(f"«{nombre}» tiene que ser true o false.")
    if not isinstance(ajustes.excluidas, list) or not all(isinstance(e, str) for e in ajustes.excluidas):
        raise ErrorAjustes("«excluidas» tiene que ser una lista de nombres, como [\"banco.exe\"].")
    return ajustes


def guardar_ajustes(ajustes):
    """Escribe en un archivo aparte y lo cambia de golpe, para que el registro no lea uno a medias."""
    RUTA_AJUSTES.parent.mkdir(parents=True, exist_ok=True)
    temporal = RUTA_AJUSTES.with_suffix(".tmp")
    temporal.write_text(json.dumps(asdict(ajustes), ensure_ascii=False, indent=2) + "\n", "utf-8")
    os.replace(temporal, RUTA_AJUSTES)


class AjustesVivos:
    """Los ajustes, releídos solo cuando cambia el archivo."""

    def __init__(self):
        self.fecha = self._fecha()
        self.valor = leer_ajustes()

    @staticmethod
    def _fecha():
        try:
            return RUTA_AJUSTES.stat().st_mtime_ns
        except OSError:
            return None

    def actuales(self):
        fecha = self._fecha()
        if fecha != self.fecha:
            try:
                self.valor = leer_ajustes()
            except ErrorAjustes as error:
                logging.error("%s Sigo con los ajustes anteriores.", error)
            self.fecha = fecha
        return self.valor

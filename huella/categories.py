"""De qué categoría es cada app, según config/categories.json, y con qué nombre se enseña."""

import json

from huella import settings

OTROS = "Otros"

# Apps cuyo archivo no se parece a su nombre. Al resto le quito ".exe" y le pongo mayúscula.
NOMBRES = {
    "applicationframehost.exe": "App de Windows",
    "code.exe": "VS Code",
    "devenv.exe": "Visual Studio",
    "excel.exe": "Excel",
    "idea64.exe": "IntelliJ IDEA",
    "ms-teams.exe": "Teams",
    "msedge.exe": "Edge",
    "olk.exe": "Outlook",
    "powerpnt.exe": "PowerPoint",
    "pycharm64.exe": "PyCharm",
    "whatsapp.exe": "WhatsApp",
    "whatsapp.root.exe": "WhatsApp",
    "windowsterminal.exe": "Terminal",
    "winword.exe": "Word",
    "capcut.exe": "CapCut",
    "explorer.exe": "Explorador de archivos",
}


class ErrorCategorias(Exception):
    """categories.json existe, pero no se entiende."""


class Categorias:
    def __init__(self, reglas):
        self.nombres = [c for c in reglas if c != OTROS] + [OTROS]
        self._de_app = {app.lower(): categoria for categoria, apps in reglas.items() for app in apps}

    def de(self, app):
        return self._de_app.get(app.lower(), OTROS)


def leer_categorias():
    try:
        reglas = json.loads(settings.RUTA_CATEGORIAS.read_text("utf-8-sig"))
        return Categorias(reglas)
    except FileNotFoundError:
        return Categorias({})
    except (ValueError, AttributeError, TypeError, OSError) as error:
        raise ErrorCategorias(f"No puedo leer {settings.RUTA_CATEGORIAS.name}: {error}") from error


def nombre_visible(app):
    """"chrome.exe" -> "Chrome"."""
    if app.lower() in NOMBRES:
        return NOMBRES[app.lower()]
    nombre = app[:-4] if app.lower().endswith(".exe") else app
    return nombre[:1].upper() + nombre[1:]

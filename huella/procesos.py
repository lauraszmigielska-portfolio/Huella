"""Arrancar y encontrar las tres piezas de Huella: el registro, el widget y el panel."""

import subprocess
import sys
import urllib.request
import webbrowser
from pathlib import Path

from huella import winapi
from huella.settings import RAIZ

PUERTO = 8502  # el 8501 es el de ATS-Check: así pueden estar abiertas las dos


def lanzar(modulo):
    """Ejecuta un módulo sin ventana. Sigue en marcha aunque se cierre quien lo lanza."""
    subprocess.Popen(
        [str(Path(sys.executable).with_name("pythonw.exe")), "-m", modulo], cwd=RAIZ, close_fds=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def arrancar_registro():
    if not winapi.registro_en_marcha():
        lanzar("huella.tracker")


def arrancar_widget():
    if not winapi.reservado(winapi.NOMBRE_WIDGET):
        lanzar("huella.widget")


def panel_abierto():
    try:
        with urllib.request.urlopen(f"http://localhost:{PUERTO}/_stcore/health", timeout=2) as respuesta:
            return respuesta.status == 200
    except OSError:
        return False


def abrir_panel():
    """Abre el panel en el navegador. Si no está en marcha, hace lo mismo que el acceso directo."""
    if panel_abierto():
        webbrowser.open(f"http://localhost:{PUERTO}")
        return
    minimizada = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=7)
    subprocess.Popen(["cmd", "/c", "Abrir Huella.bat"], cwd=RAIZ, startupinfo=minimizada,
                     creationflags=subprocess.CREATE_NEW_CONSOLE)

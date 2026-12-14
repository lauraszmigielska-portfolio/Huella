"""Lo que le pregunto a Windows: la ventana activa, la inactividad y si el registro está en marcha.

Para probarlo solo:  python -m huella.winapi
"""

import ctypes
import logging
import time
from ctypes import wintypes
from typing import NamedTuple

import psutil
import pywintypes
import win32api
import win32event
import win32gui
import win32process

# Las apps de la Microsoft Store se ven todas como este proceso; la app real está en una ventana hija.
MARCO_UWP = "applicationframehost.exe"
PANTALLA_BLOQUEO = "lockapp.exe"

NOMBRE_REGISTRO = "Local\\HuellaRegistro"
NOMBRE_WIDGET = "Local\\HuellaWidget"
NOMBRE_PARAR = "Local\\HuellaParar"


class Ventana(NamedTuple):
    app: str      # "chrome.exe"
    titulo: str


class _UltimaEntrada(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def ventana_activa():
    """La ventana en primer plano, o None si no hay ninguna o el PC está bloqueado."""
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return None
    try:
        pid = _pid(hwnd)
        app = psutil.Process(pid).name()
        if app.lower() == MARCO_UWP:
            app = _app_dentro_del_marco(hwnd, pid) or app
        titulo = win32gui.GetWindowText(hwnd)
    except (psutil.Error, pywintypes.error, ValueError):
        return None  # la ventana se ha cerrado mientras preguntaba
    return None if app.lower() == PANTALLA_BLOQUEO else Ventana(app, titulo)


def _pid(hwnd):
    return win32process.GetWindowThreadProcessId(hwnd)[1]


def _app_dentro_del_marco(hwnd, pid_marco):
    pids = []
    win32gui.EnumChildWindows(hwnd, lambda hija, _: pids.append(_pid(hija)) or True, None)
    otro = next((pid for pid in pids if pid != pid_marco), None)
    return psutil.Process(otro).name() if otro else None


def suena(app):
    """True si esa app está sonando ahora mismo: una película, un vídeo o una llamada.

    Cuenta el sonido real, no una salida de audio abierta en silencio. El navegador
    suena desde procesos hijos con el mismo nombre, así que comparo por nombre.
    """
    try:
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        for sesion in AudioUtilities.GetAllSessions():
            if sesion.Process and sesion.Process.name().lower() == app.lower():
                if sesion._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue() > 0.0005:
                    return True
    except Exception as error:  # el sonido es una ayuda: si Windows no responde, sigo sin él
        logging.warning("No he podido mirar el sonido: %s", error)
    return False


def segundos_sin_input():
    """Segundos desde la última vez que se tocó el teclado o el ratón."""
    entrada = _UltimaEntrada(cbSize=ctypes.sizeof(_UltimaEntrada))
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(entrada)):
        return 0.0
    # El contador de Windows es de 32 bits y vuelve a cero cada 49 días: con la máscara la resta sigue bien.
    return ((win32api.GetTickCount() - entrada.dwTime) & 0xFFFFFFFF) / 1000


# --- Un solo registro y un solo widget a la vez, y una forma de pedirle que pare ---------------------------------

def reservar(nombre):
    """Reserva un puesto único. Devuelve None si ya lo tiene otro programa.

    Hay que guardar lo que devuelve: Windows libera el puesto cuando se cierra el programa.
    """
    reserva = win32event.CreateMutex(None, False, nombre)
    if win32api.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        win32api.CloseHandle(reserva)
        return None
    return reserva


def reservado(nombre):
    try:
        win32api.CloseHandle(win32event.OpenMutex(0x00100000, False, nombre))  # SYNCHRONIZE
        return True
    except pywintypes.error:
        return False


def registro_en_marcha():
    return reservado(NOMBRE_REGISTRO)


def crear_aviso_parar():
    return win32event.CreateEvent(None, True, False, NOMBRE_PARAR)


def esperar(aviso, segundos):
    """Espera ese tiempo. Devuelve True si mientras tanto han pedido parar."""
    return win32event.WaitForSingleObject(aviso, int(segundos * 1000)) == win32event.WAIT_OBJECT_0


def pedir_parar():
    """Pide al registro que guarde y se cierre. Devuelve False si no había ninguno."""
    try:
        aviso = win32event.OpenEvent(0x0002, False, NOMBRE_PARAR)  # EVENT_MODIFY_STATE
    except pywintypes.error:
        return False
    win32event.SetEvent(aviso)
    win32api.CloseHandle(aviso)
    return True


if __name__ == "__main__":
    print("Ctrl+C para salir")
    try:
        while True:
            print(f"{segundos_sin_input():6.1f} s sin tocar nada | {ventana_activa()}", flush=True)
            time.sleep(2)
    except KeyboardInterrupt:
        pass

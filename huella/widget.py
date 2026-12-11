"""El resumen de hoy en el escritorio, como los widgets del iPhone:  python -m huella.widget

Es una ventana sin marco, pegada al escritorio, que no tapa a las demás. Se dibuja con Pillow.
Clic: abre el panel. Arrastrar: la mueve. Botón derecho: menú.
"""

import ctypes
import json
import logging
import threading
import time
from ctypes import wintypes
from dataclasses import replace
from datetime import datetime
from typing import NamedTuple

import pywintypes
import win32api
import win32con
import win32gui
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from huella import branding, dia, procesos, settings, storage, winapi
from huella.categories import Categorias, ErrorCategorias, leer_categorias, nombre_visible

ANCHO, ALTO, MARGEN = 344, 204, 22  # en píxeles a escala 100 %
DETALLE = 3                         # dibuja al triple y reduce, para que los bordes salgan finos
REFRESCO = 15                       # segundos entre lecturas de la base de datos


class Datos(NamedTuple):
    total: int         # segundos
    apps: tuple        # hasta 3 (nombre, segundos)
    huella: tuple      # 48 medias horas: (color o None, parte en uso)
    minuto: int        # minuto del día, para la raya de la hora
    estado: str        # "" si está registrando


# --- Datos --------------------------------------------------------------------------------------

def _en_minutos(segundos):
    """Quita los segundos sueltos: así solo se redibuja cuando cambia algo que se ve."""
    return segundos // 60 * 60 if segundos >= 60 else segundos


def leer(tema, estado):
    ahora = datetime.now()
    try:
        categorias = leer_categorias()
    except ErrorCategorias:
        categorias = Categorias({})  # el panel ya explica el error
    conn = storage.conectar()
    try:
        filas = storage.leer_sesiones(conn, dia.medianoche(ahora.date()), ahora.timestamp())
    finally:
        conn.close()
    sesiones = [(app, categorias.de(app), *resto) for app, _, *resto in filas]
    total, apps = dia.resumen(sesiones, ahora)
    colores = branding.colores_series(tema, categorias.nombres)
    huella = tuple((colores.get(c), parte) for c, parte in dia.huella_del_dia(sesiones, ahora, 30))
    return Datos(_en_minutos(total), tuple((nombre_visible(app), _en_minutos(s)) for app, s in apps[:3]),
                 huella, ahora.hour * 60 + ahora.minute, estado)


# --- Dibujo -------------------------------------------------------------------------------------

def _fuente(tema, uso, tamano, peso=400):
    """La fuente de la marca para ese uso, o la de Windows si no está."""
    for archivo in tema["font_files"]:
        if archivo["family"] == tema["fonts"][uso]:
            try:
                fuente = ImageFont.truetype(str(branding.MARCA / archivo["file"]), tamano)
                if " " in str(archivo.get("weight", "")):  # "200 800": es una fuente variable
                    fuente.set_variation_by_axes([peso])
                return fuente
            except OSError:
                break
    return ImageFont.truetype("segoeui.ttf", tamano)


def _rgba(color):
    return (*(int(color[i:i + 2], 16) for i in (1, 3, 5)), 255)


def _recortar(lienzo, texto, fuente, ancho):
    if lienzo.textlength(texto, fuente) <= ancho:
        return texto
    while texto and lienzo.textlength(texto + "…", fuente) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def dibujar(datos, tema, escala=1.0):
    """La tarjeta entera, como imagen con transparencia."""
    color = {nombre: _rgba(valor) for nombre, valor in tema["colors"].items()}

    def p(valor):
        return round(valor * escala * DETALLE)

    ancho, alto = p(ANCHO), p(ALTO)

    # Cristal ciruela con una luz rosa arriba a la derecha
    imagen = Image.new("RGBA", (ancho, alto), color["surface"])
    w, h = ancho // 8, alto // 8
    luz = Image.new("L", (w, h))
    ImageDraw.Draw(luz).ellipse([w * 0.6, -h * 0.5, w * 1.2, h * 0.65], fill=105)
    luz = luz.filter(ImageFilter.GaussianBlur(w * 0.11)).resize((ancho, alto), Image.BICUBIC)
    imagen.paste(Image.new("RGBA", (ancho, alto), color["primary"]), (0, 0), luz)
    lienzo = ImageDraw.Draw(imagen)

    lienzo.text((p(MARGEN), p(20)), datos.estado or "hoy", color["soft"], _fuente(tema, "code", p(12)))

    # El total, con las unidades en pequeño
    grande, unidad = _fuente(tema, "headings", p(46), 300), _fuente(tema, "headings", p(17), 300)
    horas, minutos = divmod(datos.total // 60, 60)
    x, base = p(MARGEN - 2), p(82)
    for numero, texto in [(horas, "h"), (minutos, "min")] if horas else [(minutos, "min")]:
        lienzo.text((x, base), str(numero), color["text"], grande, anchor="ls")
        x += lienzo.textlength(str(numero), grande) + p(3)
        lienzo.text((x, base), texto, color["text_body"], unidad, anchor="ls")
        x += lienzo.textlength(texto, unidad) + p(9)

    # El logo, apagado si no se está registrando
    try:
        logo = Image.open(branding.MARCA / "huella.png").convert("RGBA").resize((p(76), p(76)), Image.LANCZOS)
        if datos.estado:
            gris = logo.convert("LA").convert("RGBA")
            gris.putalpha(logo.getchannel("A").point(lambda a: a * 0.45))
            logo = gris
        imagen.alpha_composite(logo, (ancho - p(MARGEN + 68), p(16)))
    except OSError:
        pass

    # La huella del día, como en la cabecera del panel
    izquierda, ancho_util, suelo, altura = p(MARGEN), ancho - 2 * p(MARGEN), p(138), p(34)
    paso = ancho_util / len(datos.huella)
    for n, (tono, parte) in enumerate(datos.huella):
        x = izquierda + (n + 0.2) * paso
        barra = max(p(3), altura * parte) if tono else p(2)
        lienzo.rounded_rectangle([x, suelo - barra, x + paso * 0.6, suelo], p(1.5) if tono else 0,
                                 fill=_rgba(tono) if tono else color["surface_deep"])
    x = izquierda + ancho_util * datos.minuto / 1440
    lienzo.rectangle([x, suelo - altura - p(4), x + p(1), suelo], fill=color["shine"])

    # Las tres apps más usadas
    nombre, tiempo = _fuente(tema, "main", p(13), 600), _fuente(tema, "main", p(12))
    columna = ancho_util / 3
    for n, (app, segundos) in enumerate(datos.apps):
        x = izquierda + n * columna
        lienzo.text((x, p(151)), _recortar(lienzo, app, nombre, columna - p(10)), color["text"], nombre)
        lienzo.text((x, p(169)), dia.duracion(segundos), color["text_body"], tiempo)
    if not datos.apps:
        lienzo.text((izquierda, p(157)), "Aún no hay uso registrado hoy", color["text_body"], tiempo)

    # Filo de cromo y esquinas redondas
    def tarjeta(dentro):
        mascara = Image.new("L", (ancho, alto))
        ImageDraw.Draw(mascara).rounded_rectangle(
            [dentro, dentro, ancho - 1 - dentro, alto - 1 - dentro], p(22) - dentro, fill=255)
        return mascara

    forma = tarjeta(0)
    degradado = Image.linear_gradient("L").resize((ancho, alto))
    filo = Image.composite(Image.new("RGBA", (ancho, alto), color["surface_deep"]),
                           Image.new("RGBA", (ancho, alto), color["line"]), degradado)
    imagen.paste(filo, (0, 0), ImageChops.subtract(forma, tarjeta(p(1))))
    imagen.putalpha(forma.point(lambda a: round(a * 0.96)))
    return imagen.resize((round(ANCHO * escala), round(ALTO * escala)), Image.LANCZOS)


# --- Ventana ------------------------------------------------------------------------------------

class _Cabecera(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def _pintar(hwnd, imagen):
    """Pone la imagen en la ventana respetando la transparencia de cada píxel."""
    r, g, b, a = imagen.split()
    r, g, b = (ImageChops.multiply(canal, a) for canal in (r, g, b))  # Windows lo quiere premultiplicado
    pixeles = Image.merge("RGBA", (b, g, r, a)).tobytes()
    cabecera = _Cabecera(ctypes.sizeof(_Cabecera), imagen.width, -imagen.height, 1, 32)
    memoria = ctypes.c_void_p()
    crear = ctypes.windll.gdi32.CreateDIBSection
    crear.restype = wintypes.HBITMAP
    crear.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD]
    mapa = crear(None, ctypes.byref(cabecera), 0, ctypes.byref(memoria), None, 0)
    if not mapa:
        raise ctypes.WinError()
    ctypes.memmove(memoria, pixeles, len(pixeles))
    dc = win32gui.CreateCompatibleDC(0)
    anterior = win32gui.SelectObject(dc, mapa)
    try:
        win32gui.UpdateLayeredWindow(hwnd, 0, None, imagen.size, dc, (0, 0), 0,
                                     (win32con.AC_SRC_OVER, 0, 255, win32con.AC_SRC_ALPHA), win32con.ULW_ALPHA)
    finally:
        win32gui.SelectObject(dc, anterior)
        win32gui.DeleteObject(mapa)
        win32gui.DeleteDC(dc)


def posicion_valida(x, y, ancho, alto):
    """False si el centro queda fuera de todas las pantallas, por ejemplo al quitar un monitor."""
    return bool(win32api.MonitorFromPoint((x + ancho // 2, y + alto // 2), win32con.MONITOR_DEFAULTTONULL))


class Widget:
    CLASE = "HuellaWidget"

    def __init__(self):
        self.tema = branding.get_theme()
        self.ajustes = settings.AjustesVivos()
        self.salir = False
        self.arrastre = None      # (ratón al pulsar, ventana al pulsar, si ya se ha movido)
        self.abriendo = 0         # hasta cuándo enseñar "abriendo el panel…"
        self.leido = 0
        self.pintado = None       # (datos, escala) de lo que se ve ahora
        clase = win32gui.WNDCLASS()
        clase.lpszClassName = self.CLASE
        clase.hCursor = win32gui.LoadCursor(0, win32con.IDC_HAND)
        clase.lpfnWndProc = {
            win32con.WM_TIMER: self.al_pasar_el_tiempo,
            win32con.WM_LBUTTONDOWN: self.al_pulsar,
            win32con.WM_MOUSEMOVE: self.al_mover,
            win32con.WM_LBUTTONUP: self.al_soltar,
            win32con.WM_RBUTTONUP: self.al_pedir_menu,
            win32con.WM_MOUSEACTIVATE: lambda *_: 3,   # MA_NOACTIVATE: no le quita el teclado a otra app
            win32con.WM_DISPLAYCHANGE: self.al_cambiar_pantalla,
            0x02E0: self.al_cambiar_pantalla,          # WM_DPICHANGED
            win32con.WM_DESTROY: self.al_destruirse,
        }
        win32gui.RegisterClass(clase)

    @property
    def escala(self):
        return ctypes.windll.user32.GetDpiForWindow(wintypes.HWND(self.hwnd)) / 96

    def crear(self):
        # Al ser el escritorio su dueño, sigue a la vista con «Mostrar escritorio» (Win + D).
        escritorio = win32gui.FindWindow("Progman", None)
        self.hwnd = win32gui.CreateWindowEx(
            win32con.WS_EX_LAYERED | win32con.WS_EX_TOOLWINDOW | win32con.WS_EX_NOACTIVATE,
            self.CLASE, "Huella: resumen de hoy", win32con.WS_POPUP, 0, 0, 1, 1, escritorio, 0, 0, None)
        self.colocar()
        self.actualizar(forzar=True)
        win32gui.SetWindowPos(
            self.hwnd, win32con.HWND_BOTTOM, 0, 0, 0, 0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
        ctypes.windll.user32.SetTimer(wintypes.HWND(self.hwnd), 1, 2000, None)

    def colocar(self):
        """Donde se dejó la última vez o, si no, arriba a la derecha."""
        ancho, alto = round(ANCHO * self.escala), round(ALTO * self.escala)
        try:
            guardada = json.loads(settings.RUTA_WIDGET.read_text("utf-8"))
            x, y = int(guardada["x"]), int(guardada["y"])
            valida = posicion_valida(x, y, ancho, alto)
        except (OSError, ValueError, KeyError, TypeError):
            valida = False
        if not valida:
            principal = win32api.MonitorFromPoint((0, 0), win32con.MONITOR_DEFAULTTOPRIMARY)
            _, arriba, derecha, _ = win32api.GetMonitorInfo(principal)["Work"]
            x, y = derecha - ancho - round(24 * self.escala), arriba + round(24 * self.escala)
        self.mover(x, y)

    def mover(self, x, y):
        win32gui.SetWindowPos(self.hwnd, 0, x, y, 0, 0,
                              win32con.SWP_NOSIZE | win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)

    def estado(self):
        if time.monotonic() < self.abriendo:
            return "abriendo el panel…"
        if not winapi.registro_en_marcha():
            return "registro parado"
        return "en pausa" if self.ajustes.actuales().pausado else ""

    def actualizar(self, forzar=False):
        estado = self.estado()
        if not forzar and estado == self.pintado[0].estado and time.monotonic() - self.leido < REFRESCO:
            return
        self.leido = time.monotonic()
        nuevo = (leer(self.tema, estado), self.escala)
        if forzar or nuevo != self.pintado:
            _pintar(self.hwnd, dibujar(nuevo[0], self.tema, nuevo[1]))
            self.pintado = nuevo

    # --- Lo que manda Windows ---

    def al_pasar_el_tiempo(self, *_):
        if not self.ajustes.actuales().widget:
            self.cerrar()
            return 0
        try:
            self.actualizar()
        except storage.sqlite3.OperationalError as error:
            logging.error("El widget no ha podido leer los datos: %s", error)
        return 0

    def al_pulsar(self, *_):
        win32gui.SetCapture(self.hwnd)
        self.arrastre = (win32api.GetCursorPos(), win32gui.GetWindowRect(self.hwnd)[:2], False)
        return 0

    def al_mover(self, *_):
        if self.arrastre:
            (raton_x, raton_y), (x, y), movido = self.arrastre
            ahora_x, ahora_y = win32api.GetCursorPos()
            dx, dy = ahora_x - raton_x, ahora_y - raton_y
            if movido or max(abs(dx), abs(dy)) > 4 * self.escala:  # menos que eso es un clic
                self.arrastre = ((raton_x, raton_y), (x, y), True)
                self.mover(x + dx, y + dy)
        return 0

    def al_soltar(self, *_):
        if not self.arrastre:
            return 0
        movido, self.arrastre = self.arrastre[2], None
        win32gui.ReleaseCapture()
        if movido:
            x, y = win32gui.GetWindowRect(self.hwnd)[:2]
            settings.RUTA_WIDGET.write_text(json.dumps({"x": x, "y": y}), "utf-8")
        else:
            self.abrir_panel()
        return 0

    def abrir_panel(self):
        if time.monotonic() < self.abriendo:
            return  # ya se está abriendo
        self.abriendo = time.monotonic() + 8
        threading.Thread(target=procesos.abrir_panel, daemon=True).start()
        self.actualizar()

    def al_pedir_menu(self, *_):
        try:
            ajustes = settings.leer_ajustes()
        except settings.ErrorAjustes:
            self.abrir_panel()  # ahí se explica qué le pasa al archivo
            return 0
        menu = win32gui.CreatePopupMenu()
        opciones = ["Ver en detalle", "Reanudar" if ajustes.pausado else "Pausar", "Quitar del escritorio"]
        for n, texto in enumerate(opciones, 1):
            win32gui.AppendMenu(menu, win32con.MF_STRING, n, texto)
        win32gui.SetForegroundWindow(self.hwnd)  # si no, el menú no se cierra al pulsar fuera
        x, y = win32api.GetCursorPos()
        elegido = win32gui.TrackPopupMenu(
            menu, win32con.TPM_RETURNCMD | win32con.TPM_NONOTIFY, x, y, 0, self.hwnd, None)
        win32gui.DestroyMenu(menu)
        if elegido == 1:
            self.abrir_panel()
        elif elegido == 2:
            settings.guardar_ajustes(replace(ajustes, pausado=not ajustes.pausado))
            self.actualizar()
        elif elegido == 3:
            settings.guardar_ajustes(replace(ajustes, widget=False))
            self.cerrar()
        return 0

    def al_cambiar_pantalla(self, *_):
        self.colocar()
        self.actualizar(forzar=True)
        return 0

    def al_destruirse(self, *_):
        win32gui.PostQuitMessage(0)
        return 0

    def cerrar(self):
        self.salir = True
        win32gui.DestroyWindow(self.hwnd)


def main():
    settings.RUTA_LOG.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=settings.RUTA_LOG, encoding="utf-8", level=logging.WARNING,
                        format="%(asctime)s %(message)s")
    reserva = winapi.reservar(winapi.NOMBRE_WIDGET)
    if reserva is None:
        print("El widget ya está en el escritorio.")
        return
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # nítido en cualquier pantalla
    try:
        widget = Widget()
        while not widget.salir:
            try:
                widget.crear()
                win32gui.PumpMessages()
            except pywintypes.error as error:
                logging.error("No he podido crear el widget: %s", error)
            if not widget.salir:
                time.sleep(5)  # el Explorador de Windows se ha reiniciado: lo vuelvo a crear
    except Exception:
        logging.exception("El widget se ha cerrado por un error")
        raise


if __name__ == "__main__":
    main()

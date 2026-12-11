"""El registro: mira la ventana activa cada pocos segundos y lo convierte en sesiones.

    python -m huella.tracker            lo arranca (con pythonw, sin ventana)
    python -m huella.tracker --parar    le pide que guarde y se cierre
"""

import logging
import sys
import time

from huella import categories, privacy, settings, storage, winapi

GUARDAR_CADA = 15  # segundos: lo máximo que se pierde si el PC se apaga de golpe
SALTO = 30         # si entre dos miradas pasa más que esto, el PC ha estado suspendido


class Registrador:
    """Recibe lo que pasa en cada momento y decide qué sesiones se abren y se cierran."""

    def __init__(self, conn, categorias):
        self.conn = conn
        self.categorias = categorias
        self.id = None         # sesión abierta
        self.clave = None      # (app, inactivo) de esa sesión
        self.inicio = 0
        self.guardado = 0
        self.ultimo = None

    def mirar(self, ahora, ventana, sin_input, ajustes):
        salto = max(SALTO, ajustes.intervalo_s * 3)
        if self.ultimo is not None and not 0 <= ahora - self.ultimo <= salto:
            self.cerrar(self.ultimo)  # suspensión o cambio de hora: ese hueco no es uso
        self.ultimo = ahora

        permitido = privacy.filtrar(ventana, ajustes)
        if permitido is None:
            self.cerrar(ahora)
            return
        app, titulo = permitido
        inactivo = sin_input > ajustes.umbral_inactividad_s

        if self.clave == (app, inactivo):
            if ahora - self.guardado < GUARDAR_CADA:
                return
            if storage.poner_fin(self.conn, self.id, ahora):
                self.guardado = ahora
                return
            self.id = self.clave = None  # han borrado los datos: empiezo otra sesión desde aquí

        inicio = ahora
        if self.clave is not None and inactivo and not self.clave[1]:
            # La inactividad empezó al soltar el teclado, no al llegar al umbral.
            inicio = max(self.inicio, ahora - sin_input)
        self.cerrar(inicio)
        self.id = storage.abrir_sesion(
            self.conn, app, titulo, self.categorias.de(app), inicio, inactivo, fin=ahora)
        self.clave, self.inicio, self.guardado = (app, inactivo), inicio, ahora

    def cerrar(self, fin):
        if self.clave is None:
            return
        if int(fin) > int(self.inicio):
            storage.poner_fin(self.conn, self.id, fin)
        else:
            storage.quitar_sesion(self.conn, self.id)
        self.id = self.clave = None


def registrar():
    """Bucle principal. Termina cuando alguien llama a winapi.pedir_parar()."""
    reserva = winapi.reservar(winapi.NOMBRE_REGISTRO)
    if reserva is None:
        print("El registro ya está en marcha.")
        return
    aviso = winapi.crear_aviso_parar()
    ajustes = settings.AjustesVivos()
    conn = storage.conectar()
    registrador = Registrador(conn, categories.leer_categorias())
    try:
        parar = False
        while not parar:
            try:
                registrador.mirar(
                    time.time(), winapi.ventana_activa(), winapi.segundos_sin_input(), ajustes.actuales())
            except storage.sqlite3.OperationalError as error:
                logging.error("No he podido guardar (%s). Lo intento otra vez.", error)
            parar = winapi.esperar(aviso, ajustes.valor.intervalo_s)
    except KeyboardInterrupt:
        pass
    finally:
        registrador.cerrar(time.time())
        conn.close()


def main():
    if "--parar" in sys.argv:
        print("Registro parado." if winapi.pedir_parar() else "No había ningún registro en marcha.")
        return
    # Con pythonw no hay ventana donde ver los errores: van a un archivo.
    settings.RUTA_LOG.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=settings.RUTA_LOG, encoding="utf-8", level=logging.WARNING,
                        format="%(asctime)s %(message)s")
    try:
        registrar()
    except Exception:
        logging.exception("El registro se ha cerrado por un error")
        raise


if __name__ == "__main__":
    main()

"""Arranca todo:  python -m huella

Deja lista la marca, pone en marcha el registro y el widget, y abre el panel en el navegador.
Con --sin-panel no abre el navegador: es lo que conviene para arrancar con Windows.
"""

import subprocess
import sys

from huella import branding, procesos, settings


def main():
    branding.preparar(procesos.PUERTO)
    procesos.arrancar_registro()
    try:
        if settings.leer_ajustes().widget:
            procesos.arrancar_widget()
    except settings.ErrorAjustes as error:
        print(error)  # el panel también lo explica
    if "--sin-panel" in sys.argv:
        return 0
    if procesos.panel_abierto():
        procesos.abrir_panel()
        return 0
    print("Abriendo el panel. Puedes cerrar esta ventana cuando quieras: el registro sigue.")
    return subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py"], cwd=settings.RAIZ)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass

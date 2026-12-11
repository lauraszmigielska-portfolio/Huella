"""Privacidad: qué se puede guardar y cómo borrarlo."""


def filtrar(ventana, ajustes):
    """Lo único que se puede guardar de una ventana: (app, título), o None si no se registra nada."""
    if ventana is None or ajustes.pausado or ajustes.excluye(ventana.app):
        return None
    return ventana.app, (ventana.titulo or None) if ajustes.guardar_titulos else None


def borrar_todo(conn):
    """Borra todas las sesiones y encoge el archivo para que no quede rastro dentro."""
    with conn:
        conn.execute("DELETE FROM sessions")
    conn.execute("VACUUM")

"""Las cuentas sencillas de un día. Sin pandas, para que el widget gaste poca memoria."""

from datetime import datetime, time


def medianoche(fecha):
    return datetime.combine(fecha, time()).timestamp()


def resumen(sesiones, ahora):
    """Uso activo de hoy: (segundos en total, [(app, segundos)] de más a menos)."""
    inicio, fin = int(medianoche(ahora.date())), int(ahora.timestamp())
    apps = {}
    for app, _, desde, hasta, inactivo in sesiones:
        segundos = min(hasta, fin) - max(desde, inicio)
        if segundos > 0 and not inactivo:
            apps[app] = apps.get(app, 0) + segundos
    return sum(apps.values()), sorted(apps.items(), key=lambda par: -par[1])


def huella_del_dia(sesiones, ahora, minutos=15):
    """El día en tramos: (categoría con más uso, parte del tramo en uso), o (None, 0) si no hubo."""
    inicio, fin = int(medianoche(ahora.date())), int(ahora.timestamp())
    tramo = minutos * 60
    usos = [{} for _ in range(86400 // tramo)]
    for _, categoria, desde, hasta, inactivo in sesiones:
        t, hasta = max(desde, inicio), min(hasta, fin)
        while t < hasta and not inactivo:
            momento = datetime.fromtimestamp(t)
            corte = min(hasta, t + tramo - (momento.minute % minutos * 60 + momento.second))
            uso = usos[(momento.hour * 60 + momento.minute) // minutos]
            uso[categoria] = uso.get(categoria, 0) + corte - t
            t = corte
    return [(max(uso, key=uso.get), min(1, sum(uso.values()) / tramo)) if uso else (None, 0) for uso in usos]


def duracion(segundos):
    """"5 h 42 min", "42 min", "30 s"."""
    segundos = int(segundos)
    if segundos < 60:
        return f"{segundos} s"
    horas, minutos = divmod(segundos // 60, 60)
    if not horas:
        return f"{minutos} min"
    return f"{horas} h {minutos} min" if minutos else f"{horas} h"

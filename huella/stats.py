"""Las cuentas del panel. Todo en hora local y en segundos."""

from datetime import datetime, timedelta

import pandas as pd

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
COLUMNAS = ["app", "categoria", "fecha", "hora", "inactivo", "segundos"]


def lunes_de(fecha):
    return fecha - timedelta(days=fecha.weekday())


def trocear(sesiones, desde, hasta):
    """Corta las sesiones por horas en punto, y lo que quede fuera de [desde, hasta) lo quita.

    Así una sesión que cruza la medianoche se reparte sola entre los dos días.
    """
    trozos = []
    for app, categoria, inicio, fin, inactivo in sesiones:
        t, fin = max(inicio, int(desde)), min(fin, int(hasta))
        while t < fin:
            momento = datetime.fromtimestamp(t)
            corte = min(fin, t + 3600 - momento.minute * 60 - momento.second)
            trozos.append((app, categoria, momento.date(), momento.hour, bool(inactivo), corte - t))
            t = corte
    return pd.DataFrame(trozos, columns=COLUMNAS).astype({"inactivo": bool, "segundos": "int64"})


def activos(trozos):
    return trozos[~trozos["inactivo"]]


def total_activo(trozos):
    return int(activos(trozos)["segundos"].sum())


def total_inactivo(trozos):
    return int(trozos.loc[trozos["inactivo"], "segundos"].sum())


def por_app(trozos):
    """Segundos activos por app, de más a menos."""
    return activos(trozos).groupby("app")["segundos"].sum().sort_values(ascending=False, kind="stable")


def por_categoria(trozos):
    return activos(trozos).groupby("categoria")["segundos"].sum().sort_values(ascending=False, kind="stable")


def por_dia(trozos, primer_dia, dias=7):
    """Segundos activos de cada día, con ceros en los días sin uso."""
    fechas = [primer_dia + timedelta(days=n) for n in range(dias)]
    return activos(trozos).groupby("fecha")["segundos"].sum().reindex(fechas, fill_value=0)


def por_dia_y_hora(trozos, ahora):
    """Media de minutos activos para cada día de la semana y hora (tabla de 7 x 24).

    Divide entre las veces que ha pasado cada hueco desde el primer día con datos,
    para que los días sin encender el PC también cuenten.
    """
    minutos = pd.DataFrame(0.0, index=range(7), columns=range(24))
    if trozos.empty:
        return minutos
    for (fecha, hora), segundos in activos(trozos).groupby(["fecha", "hora"])["segundos"].sum().items():
        minutos.loc[fecha.weekday(), hora] += segundos / 60

    veces = pd.DataFrame(0, index=range(7), columns=range(24))
    dia = trozos["fecha"].min()
    while dia < ahora.date():
        veces.loc[dia.weekday()] += 1
        dia += timedelta(days=1)
    veces.loc[dia.weekday(), :ahora.hour] += 1
    return minutos / veces.clip(lower=1)


def hora_fuerte(tabla):
    """(día, hora) con más uso de media, o None si no hay ninguno."""
    if tabla.to_numpy().max() <= 0:
        return None
    return tabla.stack().idxmax()


def fecha_larga(fecha):
    """"domingo 13 de diciembre"."""
    return f"{DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}"

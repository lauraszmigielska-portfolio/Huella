"""El panel de Huella. Se abre con:  python -m huella

Los colores y las fuentes salen de branding/theme.json; las formas, de estilos.css.
"""

import time
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from huella import branding, demo, dia, privacy, procesos, settings, stats, storage, winapi
from huella.categories import ErrorCategorias, leer_categorias, nombre_visible
from huella.dia import duracion
from huella.stats import DIAS

CARPETA = Path(__file__).parent
TEMA = branding.get_theme()
COLOR = TEMA["colors"]
SEMANAS_HORAS = 4


# --- Piezas que repito --------------------------------------------------------------------------

def seccion(nombre):
    """Franja a todo el ancho. Su fondo está en estilos.css (.st-key-seccion_...)."""
    return st.container(key=f"seccion_{nombre}")


def titular(texto, nivel=2):
    """Titular grande. Lo que va entre <em> sale en cursiva y en rosa: una sola palabra."""
    st.html(f'<h{nivel} class="titular">{texto}</h{nivel}>')


def nota(texto):
    st.html(f'<p class="nota">{escape(texto)}</p>')


def tabla(columnas, filas):
    cabecera = "".join(f'<th scope="col">{escape(c)}</th>' for c in columnas)
    cuerpo = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in fila) + "</tr>" for fila in filas)
    st.html(f'<div class="tabla"><table><thead><tr>{cabecera}</tr></thead><tbody>{cuerpo}</tbody></table></div>')


def grafico(dibujo, alto, clave, alternativa):
    """Enseña un gráfico con los colores y la letra de la marca."""
    dibujo = (
        dibujo.properties(height=alto, background="transparent")
        .configure(font=TEMA["fonts"]["main"])
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=COLOR["text_body"], labelFontSize=14, labelPadding=8, title=None,
            gridColor=COLOR["surface_deep"], gridOpacity=0.6, domain=False, ticks=False,
        )
    )
    st.altair_chart(dibujo, theme=None, key=clave, alt=alternativa)


# --- Portada: qué es y si está registrando ------------------------------------------------------

def cambiar_ajustes(**cambios):
    """Cambia solo esas claves, partiendo de lo que hay ahora en el archivo."""
    settings.guardar_ajustes(settings.Ajustes(**{**vars(settings.leer_ajustes()), **cambios}))


def iniciar():
    procesos.arrancar_registro()
    for _ in range(50):  # tarda un momento en arrancar: espero como mucho 5 segundos
        if winapi.registro_en_marcha():
            return
        time.sleep(0.1)
    st.session_state.aviso = f"El registro no ha arrancado. Mira {settings.RUTA_LOG}"


def mostrar_portada():
    with seccion("portada"):
        izquierda, derecha = st.columns([3, 2], gap="large", vertical_alignment="center")
        with izquierda:
            logo = branding.logo()
            marca = f'<img src="{logo}" alt="{escape(TEMA["brand_name"])}"> Huella' if logo else "Huella"
            st.html(f'<p class="marca">{marca}</p>')
            titular("¿En qué se va tu <em>tiempo</em>?", nivel=1)
            st.html('<p class="entradilla">Lo que usas en el ordenador, medido y guardado solo en tu PC.</p>')
        with derecha, st.container(key="estado"):
            mostrar_estado()
        mostrar_huella()


def lector(leyendo=False):
    """El logo como lector de huella: una luz lo recorre mientras se registra, y si no, está apagado."""
    st.html(f'<div class="lector {"leyendo" if leyendo else ""}" aria-hidden="true">'
            '<img src="app/static/huella.svg" alt=""></div>')


@st.fragment(run_every=10)
def mostrar_estado():
    """Se refresca solo. Los botones recargan la página entera para que los ajustes también cambien."""
    if not winapi.registro_en_marcha():
        lector()
        st.html('<p class="chip falta">parado</p><p class="nota">Ahora mismo no se está midiendo nada.</p>')
        if st.button("Iniciar registro", type="primary"):
            iniciar()
            st.rerun()
    elif settings.leer_ajustes().pausado:
        lector()
        st.html('<p class="chip duda">en pausa</p><p class="nota">No se guarda nada hasta que lo reanudes.</p>')
        if st.button("Reanudar", type="primary"):
            cambiar_ajustes(pausado=False)
            st.rerun()
    else:
        lector(leyendo=True)
        st.html('<p class="chip bien">registrando</p>'
                '<p class="nota">Sigue en marcha aunque cierres esta página.</p>')
        if st.button("Pausar"):
            cambiar_ajustes(pausado=True)
            st.rerun()


# --- Datos --------------------------------------------------------------------------------------

def leer_datos(conn, ahora):
    """Lo de las últimas cuatro semanas, y el total de la semana pasada hasta este mismo momento.

    Comparar la semana a medias con la pasada entera no sería justo.
    """
    desde = dia.medianoche(ahora.date() - timedelta(days=7 * SEMANAS_HORAS - 1))
    sesiones = storage.leer_sesiones(conn, desde, ahora.timestamp())
    lunes_pasado = dia.medianoche(stats.lunes_de(ahora.date()) - timedelta(days=7))
    hace_una_semana = (ahora - timedelta(days=7)).timestamp()
    return (stats.trocear(sesiones, desde, ahora.timestamp()),
            stats.total_activo(stats.trocear(sesiones, lunes_pasado, hace_una_semana)),
            dia.huella_del_dia(sesiones, ahora))


@st.cache_data(max_entries=2)
def datos_ejemplo(ahora, _categorias, reglas):
    """reglas solo sirve para que se vuelva a calcular si cambian las categorías."""
    return leer_datos(demo.conexion(_categorias.de, ahora), ahora)


def cargar():
    """Los datos que toca enseñar, reales o de ejemplo: (categorías, ahora, lo que da leer_datos)."""
    categorias = leer_categorias()
    if st.session_state.get("ejemplo"):
        ahora = demo.momento_ejemplo(datetime.now().date())
        return categorias, ahora, datos_ejemplo(ahora, categorias, repr(vars(categorias)))
    ahora = datetime.now()
    conn = storage.conectar()
    try:
        storage.recategorizar(conn, categorias.de)
        return categorias, ahora, leer_datos(conn, ahora)
    finally:
        conn.close()


@st.fragment(run_every=30)
def mostrar_huella():
    """El día de un vistazo: una barra cada cuarto de hora, más alta cuanto más uso, con el color de su categoría."""
    categorias, ahora, (_, _, huella) = cargar()
    colores = branding.colores_series(TEMA, categorias.nombres)
    barras = []
    for n, (categoria, parte) in enumerate(huella):
        if not categoria:
            barras.append("<i></i>")
            continue
        hora = f"{n // 4}:{n % 4 * 15:02}"
        color = colores.get(categoria, TEMA["series_other"])
        barras.append(f'<i class="uso" style="--alto: {max(parte, 0.08):.0%}; background: {color}" '
                      f'title="{hora} · {escape(categoria)}"></i>')
    usadas = [c for c in colores if any(c == categoria for categoria, _ in huella)]
    leyenda = "".join(
        f'<li><span class="muestra" style="background: {colores[c]}"></span>{escape(c)}</li>' for c in usadas)
    posicion = (ahora.hour * 60 + ahora.minute) / 1440
    st.html(
        '<div class="huella"><div class="huella-cabecera"><p>Tu huella de hoy</p>'
        f'<ul class="leyenda">{leyenda}</ul></div>'
        f'<div class="pista" role="img" aria-label="Uso de hoy cada cuarto de hora. El detalle está más abajo." '
        f'style="--ahora: {posicion:.2%}">{"".join(barras)}</div>'
        '<p class="reloj"><span>0 h</span><span>6 h</span><span>12 h</span><span>18 h</span></p></div>'
    )


@st.fragment(run_every=30)
def mostrar_datos():
    categorias, ahora, (trozos, antes, _) = cargar()
    if trozos.empty:
        mostrar_vacio()
        return
    hoy = trozos[trozos["fecha"] == ahora.date()]
    mostrar_hoy(hoy, categorias, st.session_state.get("ejemplo", False))
    mostrar_semana(trozos, antes, ahora)
    mostrar_horas(trozos, ahora)


def boton_ejemplo(texto, activar, clave):
    """Recarga la página entera, porque la franja de la portada también cambia."""
    if st.button(texto, key=clave):
        st.session_state.ejemplo = activar
        st.rerun()


def mostrar_vacio():
    with seccion("hoy"):
        titular("Aún no hay <em>datos</em>")
        nota("Con el registro en marcha, usa el ordenador unos minutos y aparecerán aquí solos.")
        boton_ejemplo("Ver con datos de ejemplo", True, "ejemplo_vacio")


# --- Hoy ----------------------------------------------------------------------------------------

def mostrar_hoy(hoy, categorias, ejemplo):
    with seccion("hoy"):
        if ejemplo:
            with st.container(horizontal=True, vertical_alignment="center", key="ejemplo"):
                st.html('<p class="chip duda">datos de ejemplo, inventados</p>')
                boton_ejemplo("Volver a mis datos", False, "ejemplo_volver")
        titular("Tu día de <em>hoy</em>")
        activo = stats.total_activo(hoy)
        izquierda, derecha = st.columns([5, 7], gap="large", vertical_alignment="center")
        with izquierda:
            horas, minutos = divmod(activo // 60, 60)
            cifra = f"{horas}<small>h</small> {minutos}<small>min</small>" if horas else f"{minutos}<small>min</small>"
            st.html(
                f'<div class="total"><strong><span>{cifra}</span></strong>'
                f"<p>de uso activo</p><p>{duracion(stats.total_inactivo(hoy))} sin tocar teclado ni ratón</p></div>"
            )
        with derecha:
            if activo:
                mostrar_top(hoy, categorias)
            else:
                nota("Hoy aún no hay uso registrado.")
        if activo:
            mostrar_categorias(hoy, categorias, activo)


def mostrar_top(hoy, categorias):
    apps = stats.por_app(hoy).head(5)
    filas = "".join(
        f'<li><span class="app">{escape(nombre_visible(app))} <i>{escape(categorias.de(app))}</i></span>'
        f"<b>{duracion(segundos)}</b>"
        f'<span class="barra" style="--parte: {segundos / apps.iloc[0]:.1%}"></span></li>'
        for app, segundos in apps.items()
    )
    st.html(f'<h3>Lo que más has usado</h3><ol class="top">{filas}</ol>')


def mostrar_categorias(hoy, categorias, activo):
    colores = branding.colores_series(TEMA, categorias.nombres)
    datos = stats.por_categoria(hoy).reset_index()
    datos["tiempo"] = datos["segundos"].map(duracion)
    datos["parte"] = datos["segundos"] / activo
    # La lista a la izquierda: así la rueda no queda justo debajo del aro de cromo.
    izquierda, derecha = st.columns([7, 5], gap="large", vertical_alignment="center")
    with derecha:
        base = alt.Chart(datos)
        anillo = base.mark_arc(innerRadius=92, outerRadius=116, padAngle=0.025, cornerRadius=4).encode(
            theta=alt.Theta("segundos:Q", stack=True),
            order=alt.Order("segundos:Q", sort="descending"),
            color=alt.Color("categoria:N", legend=None,
                            scale=alt.Scale(domain=list(colores), range=list(colores.values()))),
            tooltip=[alt.Tooltip("categoria:N", title="Categoría"), alt.Tooltip("tiempo:N", title="Tiempo"),
                     alt.Tooltip("parte:Q", title="Parte", format=".0%")],
        )
        primera = datos.iloc[0]
        centro = alt.Chart(pd.DataFrame([{}]))
        cifra = centro.mark_text(
            text=f"{primera['parte'] * 100:.0f} %", fontSize=42, fontWeight=300, dy=-8,
            font=TEMA["fonts"]["headings"], color=COLOR["text"])
        nombre = centro.mark_text(text=primera["categoria"], fontSize=15, dy=26, color=COLOR["text_body"])
        resumen = ", ".join(f"{f.categoria} {f.tiempo}" for f in datos.itertuples())
        grafico(alt.layer(anillo, cifra, nombre), 260, "anillo", f"Tiempo de hoy por categorías: {resumen}.")
    with izquierda:
        filas = "".join(
            f'<li><span class="muestra" style="background: {colores.get(f.categoria, TEMA["series_other"])}"></span>'
            f"<span>{escape(f.categoria)}</span><i>{f.parte * 100:.0f} %</i><b>{f.tiempo}</b></li>"
            for f in datos.itertuples()
        )
        st.html(f'<h3>Por categorías</h3><ul class="categorias">{filas}</ul>')


# --- Semana -------------------------------------------------------------------------------------

def mostrar_semana(trozos, antes, ahora):
    lunes = stats.lunes_de(ahora.date())
    esta = stats.por_dia(trozos, lunes)
    pasada = stats.por_dia(trozos, lunes - timedelta(days=7))
    total = int(esta.sum())

    with seccion("semana"):
        titular("Tu <em>semana</em>")
        st.html(f'<p class="cifra">{duracion(total)}</p>')
        nota(comparar(total, antes))

        hoy = ahora.weekday()
        datos = pd.DataFrame({
            "dia": [d.capitalize() for d in DIAS], "corto": [d[:3] for d in DIAS],
            "esta": esta.to_numpy() / 3600, "pasada": (pasada / 3600).where(pasada > 0).to_numpy(),
            "t_esta": ["—" if n > hoy else duracion(s) for n, s in enumerate(esta)],
            "t_pasada": [duracion(s) for s in pasada],
            "es_hoy": [n == hoy for n in range(7)],
        })
        pistas = [alt.Tooltip("dia:N", title="Día"), alt.Tooltip("t_esta:N", title="Esta semana"),
                  alt.Tooltip("t_pasada:N", title="Semana pasada")]
        base = alt.Chart(datos).encode(
            x=alt.X("corto:N", sort=None, axis=alt.Axis(labelAngle=0, grid=False)), tooltip=pistas)
        eje = alt.Axis(tickCount=4, labelExpr="datum.value + ' h'")
        barras = base.mark_bar(size=24, cornerRadiusEnd=4).encode(
            y=alt.Y("esta:Q", axis=eje),
            color=alt.condition("datum.es_hoy", alt.value(COLOR["primary"]), alt.value(TEMA["series"][2])),
        )
        marcas = base.mark_tick(size=32, thickness=2, color=COLOR["metal"]).encode(y=alt.Y("pasada:Q", axis=eje))
        st.html(
            '<ul class="leyenda">'
            f'<li><span class="muestra" style="background: {COLOR["primary"]}"></span>Hoy</li>'
            f'<li><span class="muestra" style="background: {TEMA["series"][2]}"></span>Otros días</li>'
            '<li><span class="muestra raya"></span>El mismo día, la semana pasada</li></ul>'
        )
        resumen = ", ".join(f"{DIAS[n]} {duracion(s)}" for n, s in enumerate(esta) if n <= hoy)
        grafico(alt.layer(barras, marcas), 300, "barras", f"Horas activas por día esta semana: {resumen}.")
        with st.expander("Ver en tabla"):
            tabla(["Día", "Esta semana", "Semana pasada"],
                  datos[["dia", "t_esta", "t_pasada"]].itertuples(index=False))


def comparar(total, antes):
    if not antes:
        return "Aún no hay datos de la semana pasada para comparar."
    diferencia = total - antes
    if abs(diferencia) < 60:
        return "Lo mismo que la semana pasada a estas alturas."
    return f"{duracion(abs(diferencia))} {'más' if diferencia > 0 else 'menos'} que la semana pasada a estas alturas."


# --- Horas --------------------------------------------------------------------------------------

def mostrar_horas(trozos, ahora):
    medias = stats.por_dia_y_hora(trozos, ahora)
    with seccion("horas"):
        titular("Tus horas <em>fuertes</em>")
        fuerte = stats.hora_fuerte(medias)
        if fuerte is None:
            nota("Aún no hay uso activo suficiente.")
            return
        dia, hora = fuerte
        maximo = medias.loc[dia, hora]
        nota(f"Cuando más usas el ordenador es el {DIAS[dia]} de {hora} a {hora + 1} h: "
             f"{duracion(maximo * 60)} de media en las últimas {SEMANAS_HORAS} semanas.")

        datos = medias.rename_axis("dia").reset_index().melt("dia", var_name="hora", value_name="minutos")
        datos["hora"] = datos["hora"].astype(int)
        datos["nombre"] = datos["dia"].map(lambda d: DIAS[d].capitalize())
        datos["corto"] = datos["dia"].map(lambda d: DIAS[d][:3])
        datos["franja"] = datos["hora"].map(lambda h: f"{h} a {h + 1} h")
        datos["media"] = datos["minutos"].map(lambda m: duracion(m * 60))
        escala = [COLOR["surface"], COLOR["surface_deep"], COLOR["primary"], COLOR["soft"]]
        celdas = alt.Chart(datos).mark_rect(cornerRadius=4).encode(
            x=alt.X("hora:O", scale=alt.Scale(paddingInner=0.1), axis=alt.Axis(
                labelAngle=0, values=list(range(0, 24, 3)), labelExpr="datum.value + ' h'")),
            y=alt.Y("corto:N", sort=[d[:3] for d in DIAS], scale=alt.Scale(paddingInner=0.1)),
            color=alt.Color("minutos:Q", legend=None, scale=alt.Scale(
                domain=[0, maximo / 3, maximo * 2 / 3, maximo], range=escala)),
            tooltip=[alt.Tooltip("nombre:N", title="Día"), alt.Tooltip("franja:N", title="Hora"),
                     alt.Tooltip("media:N", title="Media")],
        )
        grafico(celdas, 280, "calor", f"Uso medio por día y hora. El máximo es el {DIAS[dia]} a las {hora} h.")
        st.html(f'<p class="escala"><span>0 min</span><span class="degradado" style="background: '
                f'linear-gradient(90deg, {", ".join(escala)})"></span><span>{duracion(maximo * 60)}</span></p>')
        with st.expander("Ver en tabla"):
            usadas = [h for h in medias.columns if medias[h].max() >= 0.5]
            tabla(["Minutos"] + [f"{h} h" for h in usadas],
                  [[DIAS[d].capitalize()] + [f"{medias.loc[d, h]:.0f}" for h in usadas] for d in range(7)])


# --- Ajustes ------------------------------------------------------------------------------------

def guardar(umbral, titulos, widget, excluidas):
    limpias = []
    for app in excluidas:
        app = app.strip()
        if app and not app.lower().endswith(".exe"):
            app += ".exe"
        if app and app.lower() not in {a.lower() for a in limpias}:
            limpias.append(app)
    cambiar_ajustes(umbral_inactividad_s=int(umbral), guardar_titulos=titulos, widget=widget,
                    excluidas=limpias)
    if widget:
        procesos.arrancar_widget()  # para quitarlo basta el ajuste: el widget lo ve y se cierra
    st.session_state.aviso = "Ajustes guardados."


def borrar():
    conn = storage.conectar()
    try:
        privacy.borrar_todo(conn)
        st.session_state.aviso = "Datos borrados."
    except storage.sqlite3.OperationalError as error:
        st.session_state.aviso = f"No he podido borrar los datos: {error}. Prueba otra vez."
    finally:
        conn.close()


def mostrar_ajustes(ajustes):
    conn = storage.conectar()
    try:
        apps = storage.apps_registradas(conn)
    finally:
        conn.close()
    conocidas = {e.lower() for e in ajustes.excluidas}
    opciones = ajustes.excluidas + [a for a in apps if a.lower() not in conocidas]

    with seccion("ajustes"):
        titular("Tus <em>ajustes</em>")
        with st.container(key="panel"):
            with st.form("ajustes", border=False):
                izquierda, derecha = st.columns(2, gap="large")
                with izquierda:
                    umbral = st.number_input(
                        "Segundos sin tocar nada para contar como inactividad",
                        min_value=1, value=int(ajustes.umbral_inactividad_s), step=30)
                    titulos = st.toggle("Guardar el título de cada ventana", value=ajustes.guardar_titulos)
                    st.caption("Un título puede llevar el asunto de un correo o el nombre de una página privada.")
                    widget = st.toggle("Ver el resumen en el escritorio", value=ajustes.widget)
                with derecha:
                    excluidas = st.multiselect(
                        "Apps que no se registran nunca", opciones, default=ajustes.excluidas,
                        accept_new_options=True, wrap=True, placeholder="Elige o escribe, por ejemplo banco.exe")
                    st.caption("Vale desde que guardas. Lo que ya estaba registrado se queda hasta que borres los datos.")
                if st.form_submit_button("Guardar ajustes", type="primary"):
                    guardar(umbral, titulos, widget, excluidas)
                    st.rerun()
            with st.container(horizontal=True, key="acciones"):
                with st.popover("Borrar todos los datos"):
                    st.write("Se borra todo el historial de este PC. No se puede recuperar.")
                    st.button("Sí, borrar todo", on_click=borrar)
                if winapi.registro_en_marcha():
                    st.button("Cerrar el registro", on_click=parar)
                if apps and not st.session_state.get("ejemplo"):
                    # Para hacer capturas sin enseñar datos reales. Sin datos, el botón ya sale arriba.
                    boton_ejemplo("Ver con datos de ejemplo", True, "ejemplo_ajustes")


def parar():
    winapi.pedir_parar()
    for _ in range(50):
        if not winapi.registro_en_marcha():
            break
        time.sleep(0.1)


def mostrar_pie():
    with seccion("pie"):
        izquierda, derecha = st.columns(2, gap="large", vertical_alignment="center")
        with izquierda:
            titular("Solo en tu <em>ordenador</em>")
            nota("Huella no se conecta a internet. Tus datos están en data/huella.db y puedes borrarlos cuando quieras.")
        with derecha:
            st.html(
                '<div class="autora"><p class="autora-cabecera">Hecho por</p>'
                f'<p class="autora-nombre">{escape(TEMA["brand_name"])}</p><p>Graduada en Sistemas de Información</p>'
                "<dl><div><dt>proyecto</dt><dd>Huella</dd></div><div><dt>lenguaje</dt><dd>Python</dd></div></dl></div>"
            )


# --- Página -------------------------------------------------------------------------------------

icono = CARPETA / "branding" / "huella.ico"
st.set_page_config(page_title="Huella", page_icon=str(icono) if icono.exists() else None, layout="wide")
st.html(f"<style>{branding.variables_css(TEMA)}\n{(CARPETA / 'estilos.css').read_text('utf-8')}</style>")

try:
    ajustes_actuales = settings.leer_ajustes()
    leer_categorias()
except (settings.ErrorAjustes, ErrorCategorias) as error:
    with seccion("portada"):
        st.error(f"{error}\n\nCorrige el archivo en la carpeta config y recarga la página.")
    st.stop()

if aviso := st.session_state.pop("aviso", None):
    st.toast(aviso)
mostrar_portada()
mostrar_datos()
mostrar_ajustes(ajustes_actuales)
mostrar_pie()

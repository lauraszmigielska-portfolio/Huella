"""Lee branding/theme.json y lo convierte en lo que necesita Streamlit.

No depende del resto de Huella: para otra app con Streamlit basta con copiar este archivo
y la carpeta branding/. Si falta el archivo o una clave, se usa el valor de POR_DEFECTO.
"""

import json
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).parent.parent
MARCA = RAIZ / "branding"

POR_DEFECTO = {
    "brand_name": "",
    "colors": {
        "primary": "#E65B9D", "accent": "#F078B5",
        "background": "#110D10", "surface": "#21151F", "surface_deep": "#482638",
        "text": "#F8EDF3", "text_body": "#D8D3DB", "text_muted": "#A99DA5",
        "line": "#C77A9F", "soft": "#F2B6D1", "metal": "#C8B9CE", "shine": "#F2EEF3",
    },
    "series": ["#E65B9D", "#F2EEF3", "#8A4A6B", "#C8B9CE", "#C77A9F"],
    "series_other": "#6F626B",
    "fonts": {"main": "Segoe UI", "headings": "Segoe UI", "highlight": "Georgia", "code": "Consolas"},
    "font_files": [],
    "radius": 14,
}

COLOR = re.compile(r"#[0-9a-fA-F]{6}")
FUENTE = re.compile(r"[\w \-]+")


def get_theme(carpeta=None):
    """El tema completo. Lo que falta o no vale (un color mal escrito) sale de POR_DEFECTO."""
    try:
        datos = json.loads(((carpeta or MARCA) / "theme.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        datos = {}
    if not isinstance(datos, dict):
        datos = {}

    def grupo(nombre, patron):
        propios = datos.get(nombre) if isinstance(datos.get(nombre), dict) else {}
        validos = {k: v for k, v in propios.items() if isinstance(v, str) and patron.fullmatch(v)}
        return {**POR_DEFECTO[nombre], **validos}

    series = datos.get("series")
    if not (isinstance(series, list) and series and all(isinstance(c, str) and COLOR.fullmatch(c) for c in series)):
        series = POR_DEFECTO["series"]
    otro = datos.get("series_other")
    archivos = datos.get("font_files")
    radio = datos.get("radius")
    return {
        "brand_name": str(datos.get("brand_name", POR_DEFECTO["brand_name"])),
        "colors": grupo("colors", COLOR),
        "series": series,
        "series_other": otro if isinstance(otro, str) and COLOR.fullmatch(otro) else POR_DEFECTO["series_other"],
        "fonts": grupo("fonts", FUENTE),
        "font_files": [f for f in archivos if isinstance(f, dict) and "family" in f and "file" in f]
        if isinstance(archivos, list) else [],
        "radius": radio if type(radio) in (int, float) else POR_DEFECTO["radius"],
    }


def colores_series(tema, nombres):
    """Un color fijo para cada nombre, según su orden. El último es el de «lo demás»."""
    *propios, otros = nombres
    colores = {n: tema["series"][i] if i < len(tema["series"]) else tema["series_other"]
               for i, n in enumerate(propios)}
    return {**colores, otros: tema["series_other"]}


def variables_css(tema):
    """Los colores, fuentes y esquinas como variables, para usarlos desde estilos.css."""
    lineas = [f"--{nombre.replace('_', '-')}: {color};" for nombre, color in tema["colors"].items()]
    reserva = {"main": "sans-serif", "headings": "sans-serif", "highlight": "serif", "code": "monospace"}
    lineas += [f'--font-{n}: "{f}", {reserva.get(n, "sans-serif")};' for n, f in tema["fonts"].items()]
    lineas.append(f"--radio: {tema['radius']}px;")
    return ":root { " + " ".join(lineas) + " }"


def config_streamlit(tema, puerto):
    """El contenido de .streamlit/config.toml. json.dumps sirve para poner las comillas."""
    c, f = tema["colors"], tema["fonts"]
    lineas = [
        "# Lo genera huella/branding.py a partir de branding/theme.json. No lo edites a mano.",
        "[browser]", "gatherUsageStats = false", "",
        "[server]",
        "# Solo se puede abrir desde este ordenador, no desde otros equipos de la red.",
        'address = "localhost"', f"port = {puerto}", "showEmailPrompt = false", "enableStaticServing = true", "",
        "[client]", 'toolbarMode = "minimal"', "",
        "[theme]", 'base = "dark"' if _oscuro(c["background"]) else 'base = "light"',
        f'primaryColor = "{c["primary"]}"',
        f'backgroundColor = "{c["background"]}"',
        f'secondaryBackgroundColor = "{c["surface"]}"',
        f'textColor = "{c["text"]}"',
        f'linkColor = "{c["soft"]}"',
        f'borderColor = "{c["surface_deep"]}"',
        f'font = "{f["main"]}"', f'headingFont = "{f["headings"]}"', f'codeFont = "{f["code"]}"',
        f'baseRadius = "{tema["radius"]}px"',
    ]
    for archivo in tema["font_files"]:
        lineas += [
            "", "[[theme.fontFaces]]",
            f"family = {json.dumps(str(archivo['family']), ensure_ascii=False)}",
            f"url = {json.dumps('app/static/' + str(archivo['file']))}",
            f"weight = {json.dumps(str(archivo.get('weight', '400')))}",
            f"style = {json.dumps(str(archivo.get('style', 'normal')))}",
        ]
    return "\n".join(lineas) + "\n"


def _oscuro(color):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 128


def preparar(puerto, raiz=RAIZ):
    """Deja listo lo que Streamlit lee al arrancar: su configuración y la carpeta static/.

    Streamlit solo sirve archivos desde static/, así que copio ahí las fuentes y las imágenes.
    Solo escribe lo que ha cambiado.
    """
    marca = raiz / "branding"
    config = raiz / ".streamlit" / "config.toml"
    texto = config_streamlit(get_theme(marca), puerto)
    if not config.exists() or config.read_text("utf-8") != texto:
        config.parent.mkdir(exist_ok=True)
        config.write_text(texto, "utf-8")

    for origen in [*marca.glob("fuentes/*"), *marca.glob("imagenes/*"), *marca.glob("*.svg"), marca / "logo.png"]:
        destino = raiz / "static" / origen.relative_to(marca)
        if origen.is_file() and (not destino.exists() or destino.stat().st_mtime < origen.stat().st_mtime):
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origen, destino)


def logo(raiz=RAIZ):
    """Dirección del logo, o None si la marca no tiene: entonces la app escribe su nombre."""
    return "app/static/logo.png" if (raiz / "branding" / "logo.png").is_file() else None

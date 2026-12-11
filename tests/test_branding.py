"""La marca: si falta algo en theme.json, la app arranca igual."""

import json
import tomllib

from huella import branding


def tema(carpeta, contenido):
    (carpeta / "theme.json").write_text(contenido, "utf-8")
    return branding.get_theme(carpeta)


def test_sin_archivo_o_roto(tmp_path):
    assert branding.get_theme(tmp_path) == branding.POR_DEFECTO
    assert tema(tmp_path, "{roto") == branding.POR_DEFECTO


def test_falta_una_clave_o_no_vale(tmp_path):
    t = tema(tmp_path, json.dumps({"colors": {"primary": "#123456", "text": "rojo; }"}}))
    assert t["colors"] == {**branding.POR_DEFECTO["colors"], "primary": "#123456"}
    assert t["fonts"] == branding.POR_DEFECTO["fonts"]


def test_genera_la_configuracion_y_copia_las_fuentes(tmp_path):
    marca = tmp_path / "branding"
    (marca / "fuentes").mkdir(parents=True)
    (marca / "fuentes" / "x.woff2").write_bytes(b"x")
    (marca / "theme.json").write_text(json.dumps({
        "colors": {"primary": "#123456"}, "font_files": [{"family": "X", "file": "fuentes/x.woff2"}]}), "utf-8")
    branding.preparar(8502, tmp_path)
    config = tomllib.loads((tmp_path / ".streamlit" / "config.toml").read_text("utf-8"))
    assert config["theme"]["primaryColor"] == "#123456"
    assert config["theme"]["fontFaces"][0]["url"] == "app/static/fuentes/x.woff2"
    assert config["server"]["address"] == "localhost"
    assert (tmp_path / "static" / "fuentes" / "x.woff2").exists()


def test_la_marca_de_verdad_es_valida():
    t = branding.get_theme()
    assert all((branding.MARCA / f["file"]).is_file() for f in t["font_files"])
    assert len(t["font_files"]) == 5

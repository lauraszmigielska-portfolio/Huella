# Huella

Descubre en qué se va tu tiempo en el ordenador, sin enviar nada a ninguna parte.

Huella mira qué ventana tienes delante, lo guarda en tu PC y te enseña cuánto tiempo dedicas a cada app, por día, por semana y por horas. Es para Windows.

![Panel de Huella con datos de ejemplo inventados](docs/captura.png)

## Instalación y uso

Necesitas Python 3.11 o posterior. Haz doble clic en `Abrir Huella.bat`: la primera vez instala lo necesario, después arranca el registro y abre el panel en el navegador.

Desde la terminal (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m huella
```

El registro sigue en marcha aunque cierres el panel. Se pausa y se cierra desde el propio panel. También desde la terminal:

```powershell
.venv\Scripts\python -m huella.tracker --parar
```

Después de reiniciar el PC hay que volver a abrir Huella. Para que el registro y el widget arranquen solos, pulsa `Win + R`, escribe `shell:startup` y crea ahí un acceso directo con estos datos, cambiando la ruta por la tuya:

- Destino: `C:\ruta\Huella\.venv\Scripts\pythonw.exe -m huella --sin-panel`
- Iniciar en: `C:\ruta\Huella`

El botón «Ver con datos de ejemplo» enseña el panel con un mes inventado. Sirve para probarlo o para hacer capturas sin mostrar datos reales.

## El resumen en el escritorio

![Widget con el tiempo de hoy, la huella del día y las tres apps más usadas](docs/widget.png)

Una tarjeta con el tiempo de hoy, pegada al escritorio y siempre detrás de tus ventanas.

- **Clic:** abre el panel con el detalle.
- **Arrastrar:** la cambia de sitio, y se acuerda.
- **Botón derecho:** pausar, reanudar o quitarla. Para volver a ponerla, usa los ajustes del panel.

Enseña los nombres de tus tres apps más usadas a quien mire tu pantalla. Las apps excluidas no salen nunca.

## Privacidad

Huella no se conecta a internet. El panel solo se puede abrir desde tu ordenador.

| Se guarda | No se guarda |
|---|---|
| Nombre del programa (`chrome.exe`) y su categoría | Lo que escribes, capturas de pantalla o direcciones web |
| Hora de inicio y de fin, y si estabas inactiva o inactivo | Nada mientras está en pausa o con el PC bloqueado |
| El título de la ventana, solo si lo activas | Nada de las apps excluidas |

- Está todo en `data/huella.db`, sin cifrar: quien use tu cuenta de Windows puede leerlo.
- «Borrar todos los datos» vacía la base de datos y limpia el archivo.
- `.gitignore` deja fuera `data/` y `config/settings.json`, que incluye tu lista de apps excluidas.

## Cómo cuenta el tiempo

- Cada 2 segundos mira la ventana en primer plano. Guarda sesiones con inicio y fin, no una fila por mirada.
- Si pasan 120 segundos sin tocar teclado ni ratón, ese rato cuenta como inactivo **desde la última pulsación**.
- Si la app que tienes delante suena, cuenta como uso aunque no toques nada: una película, un vídeo o una llamada. Cuando deja de sonar, la inactividad cuenta desde ese momento.
- Si el PC se suspende, ese hueco no cuenta. Si se apaga de golpe, se pierden como mucho unos 15 segundos.
- Con las flechas o el calendario de «Tu día de hoy» puedes ver cualquier día anterior y su semana.
- La comparación con la semana pasada es hasta el mismo día y hora, no con la semana entera.
- Las horas fuertes son la media de las últimas 4 semanas.

## Ajustes

`config/categories.json` dice de qué categoría es cada app. Los cambios se aplican también a lo ya guardado. Lo que no está en la lista va a «Otros».

`config/settings.json` se crea al guardar los ajustes desde el panel:

| Clave | Por defecto | Qué es |
|---|---|---|
| `intervalo_s` | 2 | Cada cuántos segundos mira |
| `umbral_inactividad_s` | 120 | Segundos sin tocar nada para contar como inactividad |
| `guardar_titulos` | `false` | Guarda el título con el que empieza cada sesión |
| `pausado` | `false` | Lo cambia el botón «Pausar» |
| `widget` | `true` | Enseña el resumen en el escritorio |
| `excluidas` | gestores de contraseñas | Apps que no se registran nunca |

## Marca

Los colores, las fuentes y las imágenes salen de `branding/`, la carpeta que comparto con mis otras apps. `huella/branding.py` lee `branding/theme.json` y genera `.streamlit/config.toml` y `static/` al arrancar. Si falta una clave, usa un valor por defecto. Si existe `branding/logo.png`, sale en la cabecera.

El logo de Huella es `branding/huella.svg`, y `huella.ico` y `huella.png` son el mismo dibujo con menos líneas, para tamaños pequeños. En el panel hace de lector: una luz lo recorre mientras se registra y se apaga en pausa.

## Limitaciones

- Leer sin tocar nada, o ver un vídeo sin sonido, cuenta como inactividad pasado el umbral.
- La música de la app que tienes delante cuenta como uso, aunque te hayas levantado.
- Solo cuenta la ventana en primer plano, aunque tengas varios monitores.
- No sabe qué web tienes abierta: el navegador es una sola app.

## Estructura

```
app.py               panel con Streamlit
estilos.css          formas de la pantalla
huella/
  __main__.py        arranca el registro y el panel
  tracker.py         registro en segundo plano
  widget.py          resumen en el escritorio
  procesos.py        arranca el registro, el widget y el panel
  winapi.py          ventana activa e inactividad
  storage.py         SQLite
  dia.py             cuentas de un día
  stats.py           cuentas de la semana y las horas
  categories.py      categoría y nombre de cada app
  privacy.py         qué se puede guardar, y borrado
  settings.py        rutas y ajustes
  branding.py        lee branding/theme.json
  demo.py            datos de ejemplo
config/              categorías y ajustes
branding/            identidad visual
tests/               pruebas con pytest
```

## Pruebas

```powershell
.venv\Scripts\python -m pytest
```

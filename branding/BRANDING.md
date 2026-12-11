# Branding

Estética femenina, oscura y futurista: elegante y tecnológica, nunca infantil. Negro, ciruela y burdeos como base, luz rosa, cristal oscuro y cromo líquido como seña de identidad.

## Cómo usarlo en otro proyecto

- **Web normal:** copia esta carpeta y enlaza `branding.css`. Abre `ejemplo.html` para ver todas las piezas.
- **Con una IA:** pega el bloque del final de este documento y adjunta la carpeta `imagenes/`.
- **App con Streamlit:** copia `estilos.css`, `.streamlit/config.toml` y `static/` de ATS-Check. Los colores se repiten en los dos primeros archivos.

## Icono

Un 76 dentro del aro de cromo, en `ats-check.ico`. El 76 es simbólico: la nota que tomo como buena. No es un corte oficial, porque cada empresa configura su ATS. Es el mismo número del círculo de la cabecera.

En tamaños pequeños el cromo no se distingue: ahí el aro es liso y, en los más pequeños, queda solo el número.

## Colores

| Nombre | Hex | Variable | Para qué |
|---|---|---|---|
| Negro | `#110D10` | `--negro` | Fondo general y texto sobre rosa o cromo |
| Ciruela | `#21151F` | `--ciruela` | Paneles, tarjetas y secciones |
| Burdeos | `#482638` | `--burdeos` | Degradados, cabeceras de tabla |
| Rosa eléctrico | `#E65B9D` | `--electrico` | Botón principal, bordes de botón, avisos |
| Rosa intenso | `#F078B5` | `--intenso` | Palabra en cursiva, números de lista, foco |
| Rosa empolvado | `#C77A9F` | `--empolvado` | Líneas y bordes finos |
| Rosa suave | `#F2B6D1` | `--suave` | Etiquetas, cifras, final del degradado |
| Perla | `#F8EDF3` | `--perla` | Texto principal |
| Lavanda | `#C8B9CE` | `--lavanda` | Detalles y degradado metálico |
| Gris | `#A99DA5` | `--gris` | Texto secundario |
| Cromo | `#D8D3DB` | `--cromo` | Párrafos |
| Reflejo | `#F2EEF3` | `--reflejo` | Brillo del filo metálico, contorno de foco |

Los oscuros mandan. El rosa señala algo: una acción, una palabra o un dato. Nunca grandes zonas de rosa plano.

### Contraste

WCAG AA pide 4,5:1 en texto normal y 3:1 en texto grande.

| Texto | Sobre negro | Sobre ciruela | Sobre burdeos |
|---|---|---|---|
| Perla | 16,90 | 15,44 | 11,43 |
| Cromo | 13,10 | 11,97 | 8,86 |
| Rosa suave | 11,38 | 10,39 | 7,69 |
| Rosa intenso | 7,40 | 6,76 | 5,01 |
| Gris | 7,40 | 6,76 | 5,00 |
| Rosa eléctrico | 5,83 | 5,33 | 3,94 (solo texto grande) |

**Nunca** texto perla sobre rosa eléctrico (2,90). Sobre rosa, el texto va en negro (5,83).

## Tipografía

| Uso | Fuente | Detalle |
|---|---|---|
| Titulares y cifras grandes | Space Grotesk 300 | Grande y fina, espaciado -0,045em. h3 y h4 en 400 |
| Palabra destacada | Cormorant Garamond cursiva 400 | 1,2 veces el tamaño del titular, en rosa intenso |
| Texto y botones | Manrope 400 y 600 | Interlineado 1,6 |
| Etiquetas, tablas y código | IBM Plex Mono 400 y 500 | Tamaño pequeño, letras algo separadas |

Las cuatro son gratuitas (licencia OFL) y están en Google Fonts y en la carpeta `fuentes/`.

| Elemento | Tamaño |
|---|---|
| h1 | 46 a 88 px, según la pantalla |
| h2 | 37 a 62 px, según la pantalla |
| h3 / h4 | 24 / 20 px |
| Entradilla | 19,2 px |
| Párrafo | 16 px |
| Texto pequeño | 14 px |

**Regla de la cursiva:** una sola palabra por titular. Nunca en párrafos ni en botones.

## Materiales

- **Cinta de cromo** (`imagenes/cinta.webp`, fondo transparente): cruza la portada por detrás de la pieza principal.
- **Halo de cromo** (`imagenes/cromo.webp`, fondo transparente): rodea el dato más importante. Cada forma sale una sola vez por página.
- **Luz rosa** (`luz_portada`, `luz_resultado`, `luz_pie`): fondos que se funden con el negro. El texto va en la zona oscura.
- **Cristal:** ciruela translúcido con desenfoque, en el panel principal y la tarjeta de autora.
- **Filo de cromo:** borde de 1 px con degradado de reflejo a burdeos y rosa suave. Solo en las piezas de cristal.
- **Brillo rosa:** al pasar el ratón por un botón o al escribir en un campo.

## Formas y movimiento

- **Esquinas:** botones y chips en píldora, 14 px en tarjetas y campos, 20 a 22 px en piezas de cristal.
- **Ancho del contenido:** 1120 px como máximo, con mucho aire entre secciones.
- **Movimiento:** la cinta se mece despacio (12 s), los textos entran subiendo 18 px y los botones suben 2 px. Se para con `prefers-reduced-motion`.

## Firma

Titular «Diseñado y programado por *Laura*» y, al lado, una tarjeta de cristal: Laura Szmigielska, graduada en Sistemas de Información, nombre del proyecto y lenguaje.

## Sí y no

| Sí | No |
|---|---|
| Rosa en una palabra, un dato o una acción | Grandes zonas de rosa plano o chillón |
| Fondos con luz y profundidad | Negro plano de lado a lado |
| Una cinta en la portada y un halo en el dato clave | Repetir la misma forma de cromo en dos sitios |
| Código o datos reales del proyecto como decoración | Llaves `{ }`, lazos, letra de píxel o estrellas infantiles |

## Para pegar en una IA

```
Aplica esta identidad visual a mi web sin cambiar sus funciones, textos ni estructura. Usa exactamente estos colores y respeta sus roles.

CONCEPTO: femenino, oscuro y futurista. Moda de lujo convertida en interfaz digital. Elegante y tecnológico; nunca infantil, ni gaming, ni plantilla corporativa.

COLORES (defínelos como variables CSS)
Superficies: --negro #110D10 (fondo), --ciruela #21151F (paneles y tarjetas), --burdeos #482638 (degradados).
Rosas: --electrico #E65B9D (acción principal y bordes de botón), --intenso #F078B5 (palabra destacada y foco), --empolvado #C77A9F (líneas finas), --suave #F2B6D1 (etiquetas y cifras).
Claros: --perla #F8EDF3 (texto), --cromo #D8D3DB (párrafos), --gris #A99DA5 (texto secundario), --lavanda #C8B9CE y --reflejo #F2EEF3 (metal).
Dominan los oscuros. El rosa solo señala algo importante. Texto sobre rosa: siempre negro.

TIPOGRAFÍA (Google Fonts)
Titulares y cifras: Space Grotesk 300, espaciado -0.045em. h1 clamp(2.9rem, 6.6vw, 5.5rem), h2 clamp(2.3rem, 5vw, 3.9rem), h3 1.5rem en peso 400.
UNA palabra de cada titular: Cormorant Garamond cursiva 400, a 1.2em, en rosa intenso.
Texto y botones: Manrope 400 y 600, interlineado 1.6. Etiquetas, tablas y código: IBM Plex Mono 400 y 500.

MATERIALES
- Cromo líquido: una cinta (cinta.webp) que cruza la portada por detrás de la pieza principal y un halo (cromo.webp) que rodea el dato más importante. Cada forma, una sola vez por página.
- Fondos con luz rosa radial que se funden con el negro. El texto, en la zona oscura.
- Paneles de cristal ciruela translúcido con desenfoque y borde de 1 px en degradado metálico: linear-gradient(150deg, #F2EEF3, #C77A9F 22%, #482638 50%, #482638 72%, #F2B6D1).
- Líneas finas en rosa empolvado al 26 %.

COMPONENTES
- Botones en píldora. Principal: degradado de #E65B9D a #F2B6D1 con texto negro. Secundario: transparente, borde rosa eléctrico y texto perla. Al pasar el ratón, brillo rosa suave y suben 2 px.
- Tarjetas y campos: fondo oscuro translúcido, borde fino, esquinas de 14 px. Foco en rosa intenso.
- Chips en píldora con IBM Plex Mono: cromo (bien), solo borde (aviso), rosa (falta). El estado se lee también en la palabra.
- Listas con el número grande en cursiva rosa.

REGLAS
- Contenido de 1120 px como máximo y mucho aire.
- Movimiento suave y lento; se desactiva con prefers-reduced-motion.
- Contraste WCAG AA en todo el texto. Sin desborde horizontal a 375 px.
```

# Plan 27.3: Tipografía, íconos e imágenes

> Instrucción para el agente de Cursor: ejecuta las tareas en orden. Después de cada tarea corre `python scripts/verify.py --fast` y revisa la pantalla indicada. No pases a la siguiente si la anterior no cumple sus criterios.

## Por qué se rehace

La versión 1 se implementó en parte y no funcionó:

- **Tipografía:** Atkinson Hyperlegible Next con Barlow Semi Condensed se ve dispareja (dos estilos que no conversan). Además quedaron archivos mal nombrados en `app/static/fonts/ttf/` (`atkinson-latin-400.woff2` dentro de la carpeta de TTF).
- **Imágenes:** las ilustraciones de `app/templates/illustrations/*.svg` son trazos simples de menos de 700 bytes. No se ven profesionales ni se entiende qué representan.
- **Íconos:** el sprite Lucide se amplió a mano y sigue mezclando estilos.

## Decisión nueva

| Elemento | Antes | Ahora | Por qué |
|---|---|---|---|
| Fuente de interfaz | Atkinson Hyperlegible Next | **IBM Plex Sans** (400, 500, 600, 700) | Sobria, técnica y muy legible. Es de la misma familia que IBM Plex Mono, que ya usa el Laboratorio, así todo se ve de una sola pieza. |
| Títulos y cifras grandes | Barlow Semi Condensed | **IBM Plex Sans Condensed** (500, 600, 700) | Misma familia, más estrecha: las lecturas grandes caben en tarjetas y en la sala sin verse apretadas. |
| Área técnica | IBM Plex Mono | IBM Plex Mono (se mantiene) | |
| Íconos | Lucide (sprite propio) | **Bootstrap Icons 1.13.2** (sprite oficial) | Más de 2.000 íconos con un solo estilo; se integran con los botones de Bootstrap. |
| Ilustraciones de vacío y error | SVG dibujados a mano | **Mosaicos de ícono con profundidad** (ver tarea 4) | Consistentes, nítidos en cualquier tamaño y fáciles de mantener. |
| Imagen principal | `login-hero.svg` | **Corte 3D de la mina** con Three.js (plan 05) + foto real de bocamina con capa oscura | Lo más característico de Vigía es la mina misma. |

Todas con licencia libre (SIL OFL para Plex, MIT para Bootstrap Icons) y servidas localmente.

## Tarea 1: Fuentes

1. **Los archivos de Plex ya están copiados** en `app/static/fonts/` (woff2 latin y latin-ext de IBM Plex Sans 400/500/600/700 + 400 itálica, IBM Plex Sans Condensed 500/600/700) y en `app/static/fonts/ttf/` (`IBMPlexSans-Regular/SemiBold/Bold/Italic.ttf`, `IBMPlexSansCondensed-SemiBold/Bold.ttf`), con `LICENSE-IBM-Plex.txt`. Comprueba que estén; **no los descargues otra vez ni los borres**.
2. Borra de `app/static/fonts/` solo lo viejo: `atkinson-*`, `barlow-*` (también dentro de `ttf/`) y cualquier archivo de `ttf/` cuyo nombre no empiece por `IBMPlex`.
3. Si algún archivo de Plex faltara: woff2 desde Fontsource (`npm pack @fontsource/ibm-plex-sans @fontsource/ibm-plex-sans-condensed`) y TTF desde el repositorio `IBM/plex`.
4. En `app/static/css/tokens.css`, reemplaza todos los `@font-face` de Atkinson y Barlow por los de Plex (uno por peso, `font-display: swap`, `unicode-range` latin y latin-ext).
5. Tokens:

```css
--font-ui:      "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
--font-display: "IBM Plex Sans Condensed", "IBM Plex Sans", "Segoe UI", sans-serif;
--font-reading: var(--font-display);
--font-tech:    "IBM Plex Mono", ui-monospace, "Cascadia Mono", monospace;
```

6. Escala (no cambia la estructura del plan anterior, solo las fuentes):

| Token | Tamaño / interlineado | Fuente | Peso | Uso |
|---|---|---|---|---|
| `--fs-kiosk` | 56 / 60 | Condensed | 700 | Sala de control |
| `--fs-display` | 36 / 42 | Condensed | 600 | Franja de estado de Hoy |
| `--fs-h1` | 28 / 34 | Plex Sans | 600 | Título de página |
| `--fs-h2` | 20 / 28 | Plex Sans | 600 | Título de bloque |
| `--fs-h3` | 16 / 24 | Plex Sans | 600 | Título de tarjeta |
| `--fs-body` | 15 / 24 | Plex Sans | 400 | Texto (Plex se ve grande; 15 px es el punto justo) |
| `--fs-small` | 13 / 20 | Plex Sans | 400 | Ayudas, tablas |
| `--fs-micro` | 12 / 16 | Plex Sans | 500 | Horas y etiquetas |
| `--fs-read-xl` | 48 | Condensed | 600 + `tnum` | Lectura protagonista |
| `--fs-read-l` | 28 | Condensed | 600 + `tnum` | Lectura en tarjeta |

7. Reglas globales en `components.css` (no en `base.css`, que desaparece en el plan 01):

```css
body { font-family: var(--font-ui); font-size: var(--fs-body); line-height: var(--lh-body); -webkit-font-smoothing: antialiased; font-feature-settings: "ss02"; }
h1, h2, h3 { letter-spacing: -0.01em; }
.display, .state-line__title, .reading, .kpi__value { font-family: var(--font-display); letter-spacing: -0.015em; }
.reading, .kpi__value, td.num, .num { font-variant-numeric: tabular-nums; }
p { max-width: 72ch; }
```

8. Precarga en `base.html` solo dos archivos: Plex Sans 400 latin y Plex Sans Condensed 600 latin.
9. `app/modules/reports/pdf_theme.py`: registra los TTF de Plex (`pdfmetrics.registerFont(TTFont("PlexSans", ...))`, etc.) y reemplaza los nombres de fuente. Si falta un archivo, usa Helvetica sin fallar.
10. `static/js/charts.js`: `textStyle.fontFamily` desde `--font-ui`; valores y etiquetas de límites con `--font-display`.

**Criterios:** no queda `Atkinson` ni `Barlow` en `app/` (`grep -rni "atkinson\|barlow" app` vacío). Las cifras de una columna quedan alineadas. Ninguna petición de fuente sale a internet. Los PDF muestran Plex (`pdffonts`).

## Tarea 2: Íconos con Bootstrap Icons

1. Usa el sprite `app/static/vendor/bootstrap-icons/1.13.2/bootstrap-icons.svg` (instalado en el plan 01).
2. Reescribe la macro `icon()` en `app/templates/components/macros.html`:

```jinja
{% macro icon(name, size=20, label=none) -%}
<svg class="bi" width="{{ size }}" height="{{ size }}" fill="currentColor"
     {% if label %}role="img" aria-label="{{ label }}"{% else %}aria-hidden="true"{% endif %}>
  <use href="/static/vendor/bootstrap-icons/1.13.2/bootstrap-icons.svg#{{ ICONS.get(name, name) }}"></use>
</svg>
{%- endmacro %}
```

3. Crea `app/shared/icons.py` con `ICONS` (nombre lógico → nombre de Bootstrap Icons) y regístralo como global de Jinja en `app/shared/templating.py`. Tabla:

| Nombre lógico | Bootstrap Icons |
|---|---|
| `hoy` | `house-door` |
| `avisos` | `bell` |
| `zonas` | `geo-alt` |
| `historial` | `clock-history` |
| `informes` | `file-earmark-bar-graph` |
| `resumen` | `graph-up-arrow` |
| `confiabilidad` | `shield-check` |
| `cargar` | `cloud-arrow-up` |
| `calidad` | `database-check` |
| `limites` | `sliders2-vertical` |
| `laboratorio` | `cpu` |
| `personas` | `people` |
| `contactos` | `telephone` |
| `pantallas` | `display` |
| `registro` | `journal-text` |
| `ayuda` | `question-circle` |
| `cuenta` | `person-circle` |
| `salir` | `box-arrow-right` |
| `menu` | `list` |
| `preguntar` | `chat-dots` |
| `volver` | `chevron-left` |
| `abrir` | `chevron-right` |
| `descargar` | `download` |
| `filtrar` | `funnel` |
| `buscar` | `search` |
| `cargando` | `arrow-repeat` |
| `sin_conexion` | `wifi-off` |
| `sonido` / `silencio` | `volume-up` / `volume-mute` |
| **Estados (reservados)** | |
| `st_normal` | `check-circle-fill` |
| `st_vigilar` | `eye-fill` |
| `st_actuar` | `exclamation-triangle-fill` |
| `st_evacuar` | `octagon-fill` (con signo de exclamación encima: `exclamation-octagon-fill`) |
| `st_sin_datos` | `question-circle` con borde punteado vía CSS (`.st-icon--sindatos`) |

4. Actualiza `copy.STATUS_ICON` para que apunte a los nombres `st_*`.
5. Reemplaza cada `icon("...")` de las plantillas por el nombre lógico. Borra `app/static/icons/sprite.svg` al terminar.
6. Agrega una prueba `tests/unit/test_icons.py`: ningún valor de `ICONS` se repite entre entradas del menú, y los íconos `st_*` solo se usan en macros de estado.

**Criterios:** el menú muestra un ícono distinto por entrada; el botón de menú móvil es la hamburguesa (`list`); los íconos de estado tienen forma distinta entre sí (círculo, ojo, triángulo, octágono, interrogación).

## Tarea 3: Imagen principal e imágenes reales

1. Convierte `app/static/img/region/bocamina.jpg` y `sala-fondo.jpg` a WebP (calidad 72, ancho 1600 y 800) con Pillow: `python -c "from PIL import Image; ..."` o `cwebp`. Guarda en `app/static/img/region/` como `bocamina-1600.webp`, `bocamina-800.webp`, etc.
2. En Ingresar, el panel izquierdo usa `<picture>` con la foto de bocamina, una capa `linear-gradient(180deg, rgba(14,17,22,.55), rgba(14,17,22,.92))` y, encima, el corte 3D de la mina (plan 05). Si WebGL no está disponible, queda la foto.
3. Borra `login-hero.svg`, `vacio-despejado.svg`, `sensor-sin-datos.svg`, `error-galeria.svg` (en `img/` y en `brand/`), las JPG originales después de convertir, y la carpeta `app/templates/illustrations/`.
4. Actualiza el isotipo y el favicon (`app/static/img/isotipo.svg`, `favicon.svg`): un arco de galería con un punto de señal, en carbón `#14191F` con el punto en cobalto `#2B45B0`. Trazo de 2 px en una retícula de 24 px.

**Criterios:** `app/static/img` pesa menos de 400 KB; Ingresar se ve con la foto real y el corte 3D en escritorio.

## Tarea 4: Mosaicos de ícono para estados vacíos y errores

En lugar de dibujos, cada estado vacío o error muestra un **mosaico**: un cuadrado de 72 px con esquinas de 18 px, fondo con degradado suave del tono correspondiente, un borde interno de 1 px más claro, sombra `--shadow-2` y un ícono grande de Bootstrap Icons en el centro. Con el puntero encima (o al aparecer), el mosaico se inclina 6° en 3D (plan 05).

Macro nueva en `macros.html`:

```jinja
{% macro icon_tile(name, tone="accent") -%}
<div class="icon-tile icon-tile--{{ tone }}" aria-hidden="true">{{ icon(name, 32) }}</div>
{%- endmacro %}
```

CSS en `components.css`:

```css
.icon-tile { width: 72px; height: 72px; border-radius: 18px; display: grid; place-items: center;
  background: linear-gradient(145deg, var(--tile-a), var(--tile-b)); color: var(--tile-ink);
  box-shadow: var(--shadow-2), inset 0 1px 0 rgba(255,255,255,.6); }
.icon-tile--accent  { --tile-a: #F2F4FD; --tile-b: #DCE2F8; --tile-ink: var(--accent); }
.icon-tile--neutral { --tile-a: #F7F8FA; --tile-b: #E4E8EE; --tile-ink: var(--text-2); }
.icon-tile--normal  { --tile-a: var(--st-normal-soft); --tile-b: #CFEBDB; --tile-ink: var(--st-normal-ink); }
```

(Agrega los hex de los degradados como tokens `--tile-*` en `tokens.css`; aquí se muestran para ubicar el tono.)

Uso por pantalla:

| Situación | Ícono | Tono |
|---|---|---|
| Sin avisos abiertos | `st_normal` | `normal` |
| Sin lecturas / sensor sin datos | `sin_conexion` | `neutral` |
| Cargar datos sin cargas | `cargar` | `accent` |
| Informes sin generados | `informes` | `accent` |
| Búsqueda o filtro sin resultados | `buscar` | `neutral` |
| 403 | `shield-lock` | `neutral` |
| 404 | `signpost-split` | `neutral` |
| 500 | `tools` | `neutral` |
| Sin conexión | `sin_conexion` | `neutral` |
| Bienvenida | `hoy` | `accent` |

Cambia la macro `empty_state(icon_name, title, text, action_href, action_label, tone)` para usar `icon_tile` y elimina el parámetro `image`.

**Criterios:** ninguna plantilla incluye archivos de `illustrations/`; todos los vacíos y errores usan `icon_tile`; en el tema noche y sala los mosaicos se ven bien (usar variantes con `[data-bs-theme="dark"] .icon-tile--...`).

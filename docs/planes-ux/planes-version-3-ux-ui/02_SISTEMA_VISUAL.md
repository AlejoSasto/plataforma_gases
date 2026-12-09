# Plan 02: sistema visual v3, "Bosque andino"

> **Para Cursor.** Este plan cambia tokens, tema de Bootstrap y fuentes. No toca la estructura de pantallas (eso es el plan 04). Al terminar, **toda** la app debe verse verde, con Lora en títulos y bordes de 4 px como máximo, sin haber editado plantillas una por una.

## 1. Idea de diseño

Vigía es una herramienta de apoyo a la seguridad en una mina que quiere mostrarse **sostenible**. El lenguaje visual sale del territorio, de tres elementos:

- **Bosque (verde profundo):** marca y acciones principales.
- **Niebla de páramo (fondo gris verdoso muy claro):** calma y lectura larga.
- **Curvas de nivel:** el dibujo topográfico de la montaña, que une minería y territorio.

Las curvas de nivel son **el único elemento decorativo** y solo aparecen en:

- la franja de marca (ingreso, recuperar e invitar);
- la cabecera de Hoy;
- los errores 403/404/500;
- la portada del PDF.

El resto es sobrio y alineado. Recurso listo: `recursos/curvas-nivel.svg`. Cópialo a `app/static/img/curvas-nivel.svg`. Usa `currentColor`, así que se tiñe con `color:`.

## 2. Paleta

Contraste y diferencia calculados (WCAG y ΔE CIE76, también simulando deuteranopía).

| Token | Valor | Uso | Contraste |
|-------|-------|-----|-----------|
| `--c-bosque` | `#1F5A3D` | Botón principal, enlaces, foco, marca | 8,1:1 sobre blanco y 7,5:1 sobre fondo |
| `--c-bosque-700` | `#174630` | Hover de botón principal | 10,7:1 |
| `--c-bosque-800` | `#123A27` | Botón pulsado (`:active`) | n/a |
| `--c-bosque-50` | `#E4EFE8` | Fondo suave (fila seleccionada, chip de filtro activo, botón secundario hover) | texto bosque encima: 6,9:1 |
| `--c-niebla` | `#F3F6F4` | Fondo de página (se mantiene) | n/a |
| `--c-blanco` | `#FFFFFF` | Superficie de tarjetas | n/a |
| `--c-roca` | `#132420` | Texto principal | 14,8:1 |
| `--c-liquen` | `#3F524C` | Texto secundario | n/a |
| `--c-musgo` | `#D6E0DA` | Bordes | n/a |
| `--c-agua` | `#0E5A6B` | **Solo** series de datos e información neutra (ya no es el acento) | n/a |

**Estados de gas: sin cambios.**

| Estado | Color |
|--------|-------|
| Normal | `#1E7F4F` |
| Vigilar | `#B08000` |
| Actuar ya | `#BF3F0B` |
| Evacuar | `#A3141E` |
| Sin datos | `#6B7584` |

**Por qué el verde de botones no se confunde con "Normal":**

- ΔE entre `#1F5A3D` y `#1E7F4F` es **19,5** (14,4 con deuteranopía). Más de 10 se distingue a simple vista.
- Además, el botón es un bloque sólido con texto blanco, mientras que "Normal" siempre es un **chip** con fondo suave, icono de check y la palabra "Normal".
- **Regla:** jamás se pinta un chip ni un fondo de estado con `--c-bosque`, ni un botón con `--st-normal`.

**Tema oscuro (sala/kiosco y preferencia del usuario):**

- `--accent: #7FC8A0` (9,6:1 sobre `#0E1214`)
- `--accent-hover: #8FD1AC`
- `--accent-text: #0E1214`
- `--accent-soft: #17302A`

### Cambios en `app/static/css/tokens.css`

```css
:root {
  /* Bosque andino (v3) */
  --c-bosque:      #1F5A3D;
  --c-bosque-700:  #174630;
  --c-bosque-800:  #123A27;
  --c-bosque-50:   #E4EFE8;

  --accent:        var(--c-bosque);
  --accent-hover:  var(--c-bosque-700);
  --accent-press:  var(--c-bosque-800);
  --accent-soft:   var(--c-bosque-50);
  --accent-text:   #FFFFFF;
  --focus:         var(--c-bosque);
  --link:          var(--c-bosque);
  --brand-bg:      var(--c-bosque);    /* franja de marca, portada PDF */
  --data-1:        var(--c-agua);      /* primera serie de gráficos */

  /* Bordes: máximo 4 px */
  --r-none:  0;
  --r-xs:    2px;   /* chips, celdas, barras de gráfico */
  --r-ctrl:  4px;   /* botones, campos */
  --r-panel: 4px;   /* tarjetas, modales, paneles */
  --r-sheet: 4px;   /* hojas laterales, drawer del asistente */
  --r-chip:  4px;   /* antes 999px */
  --r-round: 50%;   /* SOLO .dot, .avatar, .badge-dot */

  /* Sombra: una sola, muy leve */
  --shadow-1: 0 1px 2px rgb(19 36 32 / 0.06);
  --shadow-2: 0 4px 16px rgb(19 36 32 / 0.10); /* modales, menús */
}
```

- Quita `--c-agua-700` y `--c-agua-50` de los usos de acento (`grep -rn "agua" app/static/css`).
- Actualiza los bloques `[data-theme=dark]` y `.sala` con los valores oscuros de arriba.
- Actualiza también `app/shared/design_tokens.py` (`BRAND_REPORT`) para PDF y Excel:
  - `"brand": "#1F5A3D"`
  - `"brand_soft": "#E4EFE8"`
  - `"water": "#0E5A6B"` (solo series)

## 3. Tipografía: Lora + IBM Plex

Ver la explicación en el índice. Resumen: **Lora para títulos y lectura; IBM Plex Sans para interfaz y cifras.**

### Instalar Lora (archivos listos en esta carpeta)

1. Copia `fuentes-lora/woff2/*.woff2` a `app/static/fonts/lora/`.
2. Copia `fuentes-lora/ttf/*.ttf` a `app/static/fonts/ttf/` (son para ReportLab).
3. Copia `fuentes-lora/OFL-Lora.txt` a `app/static/fonts/lora/`.
4. Agrega a `app/static/vendor/VERSIONS.md`: "Lora 5.3.1 (fontsource), subconjunto latin, OFL 1.1".

En `app/static/css/fonts.css`, o donde estén hoy los `@font-face` de Plex:

```css
@font-face { font-family: "Lora"; src: url("/static/fonts/lora/lora-latin-400-normal.woff2") format("woff2"); font-weight: 400; font-style: normal; font-display: swap; }
@font-face { font-family: "Lora"; src: url("/static/fonts/lora/lora-latin-500-normal.woff2") format("woff2"); font-weight: 500; font-style: normal; font-display: swap; }
@font-face { font-family: "Lora"; src: url("/static/fonts/lora/lora-latin-600-normal.woff2") format("woff2"); font-weight: 600; font-style: normal; font-display: swap; }
@font-face { font-family: "Lora"; src: url("/static/fonts/lora/lora-latin-700-normal.woff2") format("woff2"); font-weight: 700; font-style: normal; font-display: swap; }
@font-face { font-family: "Lora"; src: url("/static/fonts/lora/lora-latin-400-italic.woff2") format("woff2"); font-weight: 400; font-style: italic; font-display: swap; }
```

Precarga en `base.html` solo `lora-latin-600-normal.woff2` y la Plex Sans 400.

### Tokens de tipografía

```css
:root {
  --font-title:   "Lora", Georgia, "Times New Roman", serif;
  --font-ui:      "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
  --font-data:    "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; /* con tabular-nums */
  --font-tech:    "IBM Plex Mono", ui-monospace, monospace;

  /* Escala 1,25 (tercera mayor), base 16 px */
  --fs-xs:      0.75rem;    /* 12 */
  --fs-small:   0.8125rem;  /* 13 */
  --fs-body:    0.9375rem;  /* 15 */
  --fs-lead:    1.0625rem;  /* 17 */
  --fs-h3:      1.125rem;   /* 18, Lora 600 */
  --fs-h2:      1.375rem;   /* 22, Lora 600 */
  --fs-h1:      1.75rem;    /* 28, Lora 600 */
  --fs-display: 2.5rem;     /* 40, Lora 600: cifras de portada y "Una zona necesita atención" */

  --lh-title: 1.2;
  --lh-body:  1.55;
  --lh-read:  1.7;   /* textos de ayuda en Lora */
}

h1, h2, h3, .h1, .h2, .h3, .card-title, .modal-title, .page-head__title, .display {
  font-family: var(--font-title);
  font-weight: 600;
  line-height: var(--lh-title);
  letter-spacing: -0.005em;
  text-wrap: balance;
}
h4, h5, h6, .h4, .h5, .h6 { font-family: var(--font-ui); font-weight: 600; }
.num, td.num, .kpi__value, .metric__value, .table-vigia td {
  font-family: var(--font-data);
  font-variant-numeric: tabular-nums lining-nums;
}
.ayuda-texto, .ayuda/page .prose { font-family: var(--font-title); line-height: var(--lh-read); max-width: 68ch; }
```

- **Prohibido:** Lora en botones, menú, tablas, campos de formulario, chips de estado y cifras de menos de 20 px.
- Las cifras grandes de KPI (`--fs-display`) sí pueden ir en Lora 600 con `font-variant-numeric: lining-nums`, que obliga a usar cifras alineadas.
- Elimina **Plex Sans Condensed** de títulos (la reemplaza Lora). Puede quedar solo para la sala/kiosco si hace falta caber en pantalla.

## 4. Bordes de 4 px como máximo

En `app/static/css/vigia-bootstrap.css`:

```css
:root, [data-bs-theme] {
  --bs-border-radius:       4px;
  --bs-border-radius-sm:    2px;
  --bs-border-radius-lg:    4px;
  --bs-border-radius-xl:    4px;
  --bs-border-radius-xxl:   4px;
  --bs-border-radius-2xl:   4px;
  --bs-border-radius-pill:  4px;
  --bs-card-border-radius:  4px;
  --bs-card-inner-border-radius: 3px;
  --bs-modal-border-radius: 4px;
  --bs-modal-inner-border-radius: 3px;
  --bs-dropdown-border-radius: 4px;
  --bs-toast-border-radius: 4px;
  --bs-btn-border-radius:   4px;
  --bs-nav-pills-border-radius: 4px;
  --bs-progress-border-radius: 2px;
}
.rounded-pill, .rounded-3, .rounded-4, .rounded-5 { border-radius: 4px !important; }
```

Además:

- Reemplaza los valores fijos: `border-radius: 16px` (icon-tile), `18px`, `14px` y `999px` por `var(--r-panel)` o `var(--r-chip)`.
- `.icon-tile` pasa a 4 px.
- En ECharts usa `itemStyle.borderRadius: 2` en las barras.
- En el 3D, las etiquetas HTML superpuestas van a 4 px.

**Guardia nueva:** `tests/guards/test_tokens_guard.py`.

```python
import re
from pathlib import Path

CSS = list(Path("app/static/css").glob("*.css"))
TPL = list(Path("app/templates").rglob("*.html"))
JS  = [p for p in Path("app/static/js").rglob("*.js")]

def test_radio_maximo_4px():
    malos = []
    for p in CSS:
        for m in re.finditer(r"border-radius\s*:\s*([^;]+);", p.read_text(encoding="utf-8")):
            for v in re.findall(r"(\d+(?:\.\d+)?)(px|rem|em)", m.group(1)):
                px = float(v[0]) * (16 if v[1] != "px" else 1)
                if px > 4:
                    malos.append((p.name, m.group(0)))
    assert not malos, malos

def test_sin_clases_redondeadas_grandes():
    malos = [(p.name, c) for p in TPL for c in re.findall(r"rounded-(?:pill|3|4|5)", p.read_text(encoding="utf-8"))]
    assert not malos, malos

def test_sin_hex_fuera_de_tokens():
    malos = []
    for p in CSS:
        if p.name in ("tokens.css",):
            continue
        malos += [(p.name, h) for h in re.findall(r"#[0-9a-fA-F]{3,8}\b", p.read_text(encoding="utf-8"))]
    for p in TPL:
        malos += [(p.name, h) for h in re.findall(r"style=\"[^\"]*#[0-9a-fA-F]{3,8}", p.read_text(encoding="utf-8"))]
    assert not malos, malos

def test_sin_style_en_linea():
    malos = [p.name for p in TPL if 'style="' in p.read_text(encoding="utf-8")]
    assert not malos, malos

def test_tokens_definidos():
    tokens = Path("app/static/css/tokens.css").read_text(encoding="utf-8")
    definidos = set(re.findall(r"(--[a-z0-9-]+)\s*:", tokens))
    for p in Path("app/static/css").glob("*.css"):
        definidos |= set(re.findall(r"(--[a-z0-9-]+)\s*:", p.read_text(encoding="utf-8")))
    usados = set()
    for p in CSS:
        usados |= set(re.findall(r"var\((--[a-z0-9-]+)", p.read_text(encoding="utf-8")))
    faltan = {u for u in usados if u not in definidos and not u.startswith("--bs-")}
    assert not faltan, faltan
```

Exclusión permitida: `border-radius: 50%` y `var(--r-round)` en `.dot`, `.avatar`, `.badge-dot` y `.dot-live`. La guardia ya lo acepta porque no lleva unidades.

## 5. Rejilla, alineación y espaciado

Una sola escala, de base 4 px:

```css
:root {
  --sp-1: 4px;  --sp-2: 8px;  --sp-3: 12px; --sp-4: 16px;
  --sp-5: 24px; --sp-6: 32px; --sp-7: 48px; --sp-8: 64px;
  --page-max: 1320px;
  --gutter: 16px;            /* móvil */
}
@media (min-width: 768px)  { :root { --gutter: 24px; } }
@media (min-width: 1200px) { :root { --gutter: 32px; } }
```

Reglas (el plan 04 las aplica por pantalla):

1. **Un ancho de contenido:** `.page { max-width: var(--page-max); margin-inline: auto; padding-inline: var(--gutter); }`. Ninguna pantalla define su propio ancho.
2. **Todo alineado a la izquierda**, en una sola línea vertical: título, subtítulo, filtros, tarjetas y tablas. Solo los estados vacíos y los errores se centran.
3. **Separación vertical fija:**
   - entre secciones, `--sp-6` (32 px);
   - entre tarjetas de una rejilla, `--sp-4` (`g-3` de Bootstrap = 16 px);
   - dentro de una tarjeta, `--sp-5` (24 px) de relleno en escritorio y `--sp-4` en móvil.
4. **Cabecera de pantalla (`page-head`)**, siempre igual:
   - fila 1: título (Lora h1) a la izquierda y acción principal a la derecha;
   - fila 2: una línea de descripción (máximo 80 caracteres) y el enlace "¿Cómo se usa?";
   - fila 3 (opcional): la barra de filtros.
5. **Máximo 2 niveles de anidación visual.** Nada de tarjetas dentro de tarjetas con borde. Dentro de una tarjeta se separa con `border-top: 1px solid var(--border)` y espacio.
6. **Rejillas:** `row-cols-1 row-cols-md-2 row-cols-xl-3` (o 4 para KPI). Todas las tarjetas de una fila tienen la misma altura (`h-100`).
7. **Botones:** altura 40 px (44 px en móvil), relleno horizontal de 16 px, texto Plex 600 a 15 px. Iconos de 18 px a la izquierda del texto, separados 8 px.
8. **Tablas:** cabecera Plex 600 a 13 px en `--text-2`, sin mayúsculas. Filas de 44 px y cifras alineadas a la derecha. La primera columna (nombre) es la única que puede partir líneas.

## 6. Botones (verde)

| Variante | Fondo | Texto | Borde | Hover | Uso |
|----------|-------|-------|-------|-------|-----|
| Principal `.btn-primary` | `--c-bosque` | blanco | n/a | `--c-bosque-700` | Una sola acción principal por pantalla o modal |
| Secundario `.btn-outline-primary` | transparente | `--c-bosque` | 1 px `--c-bosque` | fondo `--c-bosque-50` | Acciones de apoyo |
| Discreto `.btn-link` | n/a | `--c-bosque`, subrayado al pasar | n/a | n/a | "Ver detalle", "Ver todos" |
| Peligro `.btn-danger` | `--st-evacuar` | blanco | n/a | n/a | Solo eliminar o revocar, siempre con confirmación (M8) |

En `vigia-bootstrap.css`, mapea `--bs-primary`, `--bs-primary-rgb`, `--bs-btn-*` de `.btn-primary` y `.btn-outline-primary`, `--bs-link-color` y `--bs-focus-ring-color` a los tokens bosque. El foco es un anillo de 2 px `--focus` con 2 px de separación.

Estados: deshabilitado (opacidad 0,5), **ocupado** (plan 03, con spinner) y pulsado (`--c-bosque-800`).

## Criterios de aceptación

- [ ] `pytest tests/guards/test_tokens_guard.py` pasa.
- [ ] Todos los botones principales de la app son verde bosque. `grep -rn "btn-info\|btn-secondary" app/templates` devuelve 0, o solo casos justificados.
- [ ] Los títulos se ven en Lora y las tablas y cifras en Plex con números tabulares.
- [ ] Ningún borde supera 4 px (revisión visual con las capturas del plan 08).
- [ ] Con un simulador de daltonismo, el botón principal y el chip "Normal" se distinguen.

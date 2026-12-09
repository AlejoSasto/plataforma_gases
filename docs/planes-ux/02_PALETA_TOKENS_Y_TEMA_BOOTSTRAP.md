# Plan 27.2: Paleta «Páramo», tokens y tema de Bootstrap

> Instrucción para el agente de Cursor: ejecuta las tareas en orden. Al terminar cada una corre `python scripts/verify.py --fast`. Reemplaza por completo lo que haya quedado de la versión 1 de este plan (cobalto `#2B45B0` y riel blanco con acento azul).

## Objetivo

Una paleta **orientada al desarrollo sostenible y al medio ambiente**, sobria y profesional, para una herramienta de **apoyo a la seguridad minera**. El color de marca transmite agua, páramo y vegetación andina; el color fuerte de alerta sigue reservado para los estados de gas y es inequívoco.

## Concepto: «Páramo»

Cundinamarca es tierra de páramos, que son las fábricas de agua del país. La minería responsable convive con ellos. La interfaz toma de ahí sus tonos:

- **Agua de páramo** (verde petróleo) como color de marca y acción: sereno, confiable y ambiental, pero claramente distinto del verde de «Normal».
- **Neutros con un leve tinte verde** (niebla, liquen, roca andina) en lugar de grises fríos.
- **Los estados de gas no se tocan en su lógica**: verde, ámbar, naranja, rojo y gris, siempre con ícono y palabra.

Regla clave para que no haya confusión: **el verde de marca es azulado y el verde de «Normal» es verde hoja**, con una diferencia ΔE de 43,6 en visión normal y 35,9 con deuteranopía. Además, el verde de marca **nunca** aparece en insignias, puntos ni bordes de estado.

## Paleta base

| Nombre | Hex | Uso |
|---|---|---|
| Niebla de páramo | `#F3F6F4` | Fondo general |
| Blanco | `#FFFFFF` | Superficies, tarjetas, riel |
| Roca andina | `#132420` | Texto principal |
| Liquen | `#3F524C` | Texto secundario |
| Frailejón | `#56685F` | Ayudas, horas, etiquetas |
| Musgo claro | `#D6E0DA` | Bordes y separadores |
| Agua de páramo | `#0E5A6B` | Acción principal, enlaces, foco, marca |
| Agua profunda | `#0A4452` | Acción al pasar el puntero o presionar |
| Agua clara | `#E2F0F2` | Fondo de elemento activo, selección |

## Tokens (modo claro)

Reemplaza en `app/static/css/tokens.css` el bloque de paleta y roles. Conserva los nombres de los roles (`--bg`, `--text`, `--accent`…) para no romper plantillas.

```css
:root {
  /* Paleta base «Páramo» */
  --c-niebla:     #F3F6F4;
  --c-blanco:     #FFFFFF;
  --c-roca:       #132420;
  --c-liquen:     #3F524C;
  --c-frailejon:  #56685F;
  --c-musgo:      #D6E0DA;
  --c-agua:       #0E5A6B;
  --c-agua-700:   #0A4452;
  --c-agua-50:    #E2F0F2;

  /* Roles */
  --bg:            var(--c-niebla);
  --surface:       var(--c-blanco);
  --surface-2:     #EBF0ED;
  --surface-sunk:  #E3EAE6;
  --border:        var(--c-musgo);
  --border-strong: #B5C4BC;   /* separadores marcados (decorativo) */
  --border-field:  #738A80;   /* campos, casillas, selectores: 3,7:1 (WCAG 1.4.11) */
  --text:          var(--c-roca);
  --text-2:        var(--c-liquen);
  --text-3:        var(--c-frailejon);
  --accent:        var(--c-agua);
  --accent-hover:  var(--c-agua-700);
  --accent-soft:   var(--c-agua-50);
  --accent-text:   #FFFFFF;
  --focus:         var(--c-agua);
  --focus-ring:    0 0 0 3px rgba(14, 90, 107, 0.35);

  /* Riel */
  --rail-bg:        var(--c-blanco);
  --rail-border:    var(--c-musgo);
  --rail-text:      var(--c-liquen);
  --rail-muted:     var(--c-frailejon);
  --rail-active:    var(--c-agua);
  --rail-active-bg: var(--c-agua-50);

  /* Gráficos */
  --chart-measured:  var(--c-roca);
  --chart-expected:  var(--c-agua);
  --chart-band:      rgba(14, 90, 107, 0.12);
  --chart-grid:      #E3EAE6;
  --chart-neutral-1: #0E5A6B;   /* series que NO son estados: comparar zonas o gases */
  --chart-neutral-2: #5E9AA0;
  --chart-neutral-3: #3F524C;
  --chart-neutral-4: #A9BDB3;   /* solo con etiqueta directa: 2:1 sobre blanco */

  /* Estados operativos: la ÚNICA fuente de color fuerte (no cambian de lógica) */
  --st-normal:   #1E7F4F; --st-normal-soft:   #E6F4EC; --st-normal-ink:   #14583A;
  --st-vigilar:  #B08000; --st-vigilar-soft:  #FDF3D3; --st-vigilar-ink:  #5E3D00;
  --st-actuar:   #BF3F0B; --st-actuar-soft:   #FDEBE1; --st-actuar-ink:   #8A2E08;
  --st-evacuar:  #A3141E; --st-evacuar-soft:  #FCE6E7; --st-evacuar-ink:  #7F0F17;
  --st-sindatos: #6B7584; --st-sindatos-soft: #ECEFF3; --st-sindatos-ink: #3A4350;

  /* Elevación en tres niveles */
  --shadow-1: 0 1px 2px rgba(19, 36, 32, 0.06), 0 1px 1px rgba(19, 36, 32, 0.04);
  --shadow-2: 0 8px 20px rgba(19, 36, 32, 0.08), 0 2px 4px rgba(19, 36, 32, 0.05);
  --shadow-float: 0 18px 44px rgba(19, 36, 32, 0.16), 0 4px 10px rgba(19, 36, 32, 0.06);

  /* Fondos de mosaicos de ícono (plan 03) */
  --tile-accent-a: #F1F8F9; --tile-accent-b: #D3E8EC;
  --tile-neutral-a: #F6F8F7; --tile-neutral-b: #E1E8E4;
}
```

### Modo oscuro: sala de control y turno de noche

```css
[data-theme="sala"], [data-theme="noche"] {
  --bg: #0E1214; --surface: #141A1C; --surface-2: #1B2326; --surface-sunk: #0A0D0E;
  --border: #26312F; --border-strong: #34433F; --border-field: #6E827A;
  --text: #E6ECE9; --text-2: #A7B5AF; --text-3: #8A9A93;
  --accent: #7CC3CF; --accent-hover: #A2D6DE; --accent-soft: #15302F; --accent-text: #0E1214;
  --rail-bg: #0A0D0E; --rail-border: #1E2826; --rail-text: #A7B5AF; --rail-active: #7CC3CF; --rail-active-bg: #15302F;
  --chart-measured: #E6ECE9; --chart-expected: #7CC3CF; --chart-band: rgba(124, 195, 207, 0.18); --chart-grid: #222C2A;

  --st-normal:   #3DBE80; --st-normal-soft:   #10281C; --st-normal-ink:   #86E0B3;
  --st-vigilar:  #F5C842; --st-vigilar-soft:  #2C220C; --st-vigilar-ink:  #F8D57A;
  --st-actuar:   #FF7A3D; --st-actuar-soft:   #33190C; --st-actuar-ink:   #FFB98F;
  --st-evacuar:  #FF4F5A; --st-evacuar-soft:  #3A1114; --st-evacuar-ink:  #FFA3A6;
  --st-sindatos: #8A94A3; --st-sindatos-soft: #1C2129; --st-sindatos-ink: #BCC4CF;
}
[data-theme="sala"] { font-size: 135%; }
```

### Contraste verificado (WCAG 2.1)

| Par | Contraste | Mínimo | Resultado |
|---|---|---|---|
| Roca andina sobre niebla | 14,8:1 | 4,5 | AAA |
| Liquen sobre niebla | 7,7:1 | 4,5 | AAA |
| Frailejón sobre niebla / superficie 2 / blanco | 5,5 / 5,2 / 5,9:1 | 4,5 | AA |
| Blanco sobre agua de páramo (botón principal) | 7,8:1 | 4,5 | AAA |
| Blanco sobre agua profunda (presionado) | 10,7:1 | 4,5 | AAA |
| Agua de páramo sobre agua clara (elemento activo) | 6,7:1 | 4,5 | AA |
| Borde de campo `#738A80` sobre blanco / niebla | 3,7 / 3,4:1 | 3,0 | Cumple |
| Tinta de estado sobre su fondo suave (5 estados) | 7,3 a 8,9:1 | 4,5 | AAA |
| Sólido de estado sobre niebla (íconos, barras) | 3,3 a 7,2:1 | 3,0 | Cumple |
| Oscuro: texto 3 `#8A9A93` sobre superficie | 6,0:1 | 4,5 | AA |
| Oscuro: acento `#7CC3CF` sobre superficie | 8,9:1 | 4,5 | AAA |

### Distinción con daltonismo (ΔE CIELAB)

| Par | Normal | Deuteranopía | Protanopía |
|---|---|---|---|
| Marca (agua) / Normal | 43,6 | 35,9 | 38,9 |
| Marca (agua) / Sin datos | 21,4 | 17,2 | |
| Vigilar / Actuar ya | 42,6 | 10,8 (antes 5,1) | 21,4 |
| Actuar ya / Evacuar | 22,2 | 18,8 | 26,1 |

Con cinco niveles el color solo no basta: la **doble codificación es obligatoria** (tarea 5).

## Tarea 1: Tokens

1. Reemplaza los bloques de paleta, roles, modo oscuro y sombras de `tokens.css` por los de arriba.
2. Actualiza `app/shared/design_tokens.py` (`LIGHT`, `STATUS`, `SALA`) con los mismos valores.
3. Amplía `tests/unit/test_contrast.py` con todos los pares de la tabla y agrega `tests/unit/test_tokens_sync.py`, que lea `tokens.css` con una expresión regular y compare con `design_tokens.py`.

## Tarea 2: Tema de Bootstrap (`app/static/css/vigia-bootstrap.css`)

Crea el archivo. Solo conecta tokens con Bootstrap; no define colores nuevos.

```css
:root, [data-bs-theme="light"] {
  --bs-body-bg: var(--bg);               --bs-body-color: var(--text);
  --bs-secondary-color: var(--text-2);   --bs-tertiary-color: var(--text-3);
  --bs-secondary-bg: var(--surface-2);   --bs-tertiary-bg: var(--surface-sunk);
  --bs-border-color: var(--border);      --bs-border-color-translucent: var(--border);
  --bs-emphasis-color: var(--text);
  --bs-primary: var(--accent);           --bs-primary-rgb: 14, 90, 107;
  --bs-primary-text-emphasis: var(--accent-hover);
  --bs-primary-bg-subtle: var(--accent-soft); --bs-primary-border-subtle: #B9DBE1;
  --bs-link-color: var(--accent);        --bs-link-color-rgb: 14, 90, 107;
  --bs-link-hover-color: var(--accent-hover); --bs-link-hover-color-rgb: 10, 68, 82;
  --bs-focus-ring-color: rgba(14, 90, 107, 0.35);
  --bs-body-font-family: var(--font-ui); --bs-body-font-size: var(--fs-body); --bs-body-line-height: var(--lh-body);
  --bs-border-radius: var(--r-ctrl);     --bs-border-radius-lg: var(--r-panel);
  --bs-border-radius-xl: var(--r-sheet); --bs-border-radius-pill: var(--r-chip);
  --bs-box-shadow-sm: var(--shadow-1);   --bs-box-shadow: var(--shadow-2); --bs-box-shadow-lg: var(--shadow-float);
}
[data-bs-theme="dark"] {
  --bs-body-bg: var(--bg); --bs-body-color: var(--text); --bs-secondary-color: var(--text-2);
  --bs-border-color: var(--border); --bs-secondary-bg: var(--surface-2); --bs-tertiary-bg: var(--surface-sunk);
  --bs-primary-rgb: 124, 195, 207; --bs-link-color: var(--accent); --bs-link-color-rgb: 124, 195, 207;
}
.btn-primary {
  --bs-btn-bg: var(--accent); --bs-btn-border-color: var(--accent); --bs-btn-color: var(--accent-text);
  --bs-btn-hover-bg: var(--accent-hover); --bs-btn-hover-border-color: var(--accent-hover); --bs-btn-hover-color: var(--accent-text);
  --bs-btn-active-bg: var(--accent-hover); --bs-btn-active-border-color: var(--accent-hover);
  --bs-btn-disabled-bg: var(--accent); --bs-btn-disabled-border-color: var(--accent);
  --bs-btn-focus-shadow-rgb: 14, 90, 107;
}
.btn-outline-primary {
  --bs-btn-color: var(--accent); --bs-btn-border-color: var(--accent);
  --bs-btn-hover-bg: var(--accent); --bs-btn-hover-border-color: var(--accent); --bs-btn-hover-color: var(--accent-text);
  --bs-btn-active-bg: var(--accent-hover); --bs-btn-focus-shadow-rgb: 14, 90, 107;
}
.form-control, .form-select, .form-check-input { border-color: var(--border-field); }
.form-control:focus, .form-select:focus { border-color: var(--accent); box-shadow: var(--focus-ring); }
.form-check-input:checked { background-color: var(--accent); border-color: var(--accent); }
.nav-pills { --bs-nav-pills-link-active-bg: var(--accent-soft); --bs-nav-pills-link-active-color: var(--accent); }
.nav-tabs  { --bs-nav-tabs-link-active-color: var(--accent); --bs-nav-tabs-link-active-border-color: var(--border) var(--border) var(--surface); }
.page-link { --bs-pagination-color: var(--accent); --bs-pagination-active-bg: var(--accent); --bs-pagination-active-border-color: var(--accent); }
.progress  { --bs-progress-bar-bg: var(--accent); }
```

**Colores semánticos de Bootstrap prohibidos en la interfaz:** `success`, `warning`, `danger`, `info` (en `btn-*`, `bg-*`, `text-*`, `alert-*`, `border-*`, `text-bg-*`). Se confundirían con los estados de gas. Crea `tests/guards/test_no_bootstrap_semantic_colors.py` que falle si aparecen en `app/templates` o `app/static/js`. Los estados usan las clases propias del plan 04.

## Tarea 3: Quitar colores en duro

- `layout.css`, `components.css` y `charts.js`: reemplaza cualquier hex o `rgb()` por tokens. Si falta uno, créalo en `tokens.css` con nombre de rol.
- `app/modules/reports/pdf_theme.py`: `INK`, `ACCENT`, `MUTED`, `LINE_COLOR`, `HEADER_BG`, `SOFT` y los de estado deben leer de `design_tokens.py`.
- Elimina `.rail__strata`, `--c-retorno`, `--c-lampara` y cualquier rastro de `#1C5A8E` y `#2B45B0`.

## Tarea 4: Riel

```css
.rail { background: var(--rail-bg); border-right: 1px solid var(--rail-border); }
.rail .nav-link { color: var(--rail-text); border-radius: var(--r-ctrl); display: flex; gap: .75rem; align-items: center; padding: .55rem .75rem; }
.rail .nav-link:hover { background: var(--surface-2); color: var(--text); }
.rail .nav-link.active, .rail .nav-link[aria-current="page"] { background: var(--rail-active-bg); color: var(--rail-active); font-weight: 600; }
.rail__group-title { color: var(--rail-muted); font-size: var(--fs-micro); font-weight: 500; padding: 1rem .75rem .25rem; }
```

## Tarea 5: Doble codificación de estados

- Ícono exclusivo por estado (plan 03): círculo con visto, ojo, triángulo, octágono, interrogación punteada.
- Palabra siempre visible junto al ícono.
- Barra lateral de 4 px con el color sólido en tarjetas y filas de estado (Evacuar: 6 px y fondo suave en toda la tarjeta).
- En gráficos, cada límite con etiqueta y estilo propio: Vigilar punteada, Actuar ya discontinua, Evacuar continua gruesa.

## Tarea 6: Selector de tema

En «Mi cuenta», un control de tres opciones: Claro, Noche, Automático. Guarda en `localStorage` (`vigia.theme`) y aplica `data-theme` y `data-bs-theme` en `<html>`. **El código que aplica el tema al cargar debe ir en un archivo externo** `app/static/js/theme-init.js` cargado en `<head>` **sin** `defer`, porque la política de seguridad del sitio (`script-src 'self'`) bloquea los `<script>` en línea. Hoy `base.html` tiene ese código en línea y por eso el modo noche no funciona.

## Criterios de aceptación

- [ ] `tokens.css`, `design_tokens.py` y `vigia-bootstrap.css` usan la paleta Páramo y la prueba de sincronía pasa.
- [ ] `test_contrast.py` cubre la tabla y pasa.
- [ ] `grep -rniE "#1C5A8E|#2B45B0" app` no devuelve nada.
- [ ] `test_no_bootstrap_semantic_colors.py` pasa.
- [ ] No hay hex en duro en `components.css`, `layout.css` ni `motion.css`.
- [ ] El modo noche se activa desde «Mi cuenta» y se mantiene al recargar, sin errores de CSP en la consola.
- [ ] Con el simulador de daltonismo de Chrome (Deuteranopia, Protanopia, Achromatopsia), los cinco estados se distinguen por ícono y palabra.

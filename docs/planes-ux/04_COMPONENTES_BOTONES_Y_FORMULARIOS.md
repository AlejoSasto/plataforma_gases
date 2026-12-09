# Plan 27.4: Componentes sobre Bootstrap 5.3: botones, estados, tarjetas, formularios, tablas y diálogos

> Instrucción para el agente de Cursor: ejecuta las tareas en orden. Cada componente vive en `app/templates/components/macros.html` (marcado) y en `app/static/css/components.css` (estilo propio de Vigía). No escribas estilos en línea. Después de cada tarea abre `/_componentes` (catálogo, solo en local) y verifica que el componente se ve en claro y en noche.

## Objetivo

Que cada pieza de la interfaz se sienta **sólida, táctil y profesional**: botones con peso y respuesta al toque, tarjetas con profundidad, formularios claros, y estados de gas imposibles de confundir. Hoy hay tres sistemas de botones mezclados (`btn-ghost`, `btn--quiet`, `btn--ghost` que ni existe) y tarjetas planas dentro de tarjetas.

## Tarea 1: Botones

### Jerarquía (una sola acción principal por pantalla)

| Nivel | Clase Bootstrap | Uso | Ejemplo |
|---|---|---|---|
| Principal | `btn btn-primary` | La acción que la pantalla espera | «Ver qué hacer», «Descargar informe», «Guardar límite» |
| Secundaria | `btn btn-outline-primary` | Acción alternativa importante | «Ya lo vi» |
| Terciaria | `btn btn-light border` | Acciones neutras | «Cancelar», «Filtrar» |
| Silenciosa | `btn btn-link` | Navegación menor | «Ver todos los avisos» |
| Crítica | `btn btn-st-evacuar` (propia) | **Solo** cerrar un aviso de Evacuar o desactivar una persona, con confirmación | «Cerrar aviso de Evacuar» |
| Solo ícono | `btn btn-icon` (propia) + `aria-label` | Barra superior | Avisos, Preguntar, Ayuda |

Tamaños: `btn-lg` (48 px de alto) en Ingresar y en las acciones de los avisos; normal (40 px) en el resto; `btn-sm` (32 px) solo en tablas. En móvil todos ≥ 44 px.

### Estilo propio (en `components.css`)

```css
.btn { font-weight: 600; letter-spacing: .005em; display: inline-flex; align-items: center; gap: .5rem;
  transition: transform var(--dur-fast) var(--ease), box-shadow var(--dur) var(--ease), background-color var(--dur) var(--ease); }
.btn-primary { box-shadow: 0 1px 0 rgba(255,255,255,.18) inset, 0 2px 6px rgba(14, 90, 107, .28); }
.btn-primary:hover { transform: translateY(-1px); box-shadow: 0 1px 0 rgba(255,255,255,.18) inset, 0 6px 14px rgba(14, 90, 107, .30); }
.btn:active { transform: translateY(1px) scale(.99); box-shadow: none; }
.btn-icon { width: 40px; height: 40px; padding: 0; justify-content: center; border-radius: 12px; color: var(--text-2); background: transparent; border: 0; }
.btn-icon:hover { background: var(--surface-2); color: var(--text); }
.btn-st-evacuar { background: var(--st-evacuar); border-color: var(--st-evacuar); color: #fff; }
.btn.is-loading { pointer-events: none; opacity: .85; }
.btn.is-loading .bi { animation: spin 900ms linear infinite; }
@media (prefers-reduced-motion: reduce) { .btn, .btn:hover, .btn:active { transform: none; transition: none; } }
```

(Los RGB de las sombras deben salir de tokens: crea `--accent-shadow: rgba(14, 90, 107, .28)`.)

### Macro

```jinja
{% macro button(label, kind="primary", icon_name=none, href=none, type="button", size=none, attrs={}) -%}
{% set cls = {"primary":"btn-primary","secondary":"btn-outline-primary","neutral":"btn-light border","link":"btn-link","critical":"btn-st-evacuar"}[kind] %}
{% if href %}<a class="btn {{ cls }}{% if size %} btn-{{ size }}{% endif %}" href="{{ href }}"{{ attrs|xmlattr }}>
{% else %}<button type="{{ type }}" class="btn {{ cls }}{% if size %} btn-{{ size }}{% endif %}"{{ attrs|xmlattr }}>{% endif %}
  {% if icon_name %}{{ icon(icon_name, 18) }}{% endif %}<span>{{ label }}</span>
{% if href %}</a>{% else %}</button>{% endif %}
{%- endmacro %}
```

### Estado de carga (en `app.js`)

`PG.busy(btn, copy.BUSY.saving)` agrega `.is-loading`, `aria-busy="true"`, `disabled`, cambia el texto a gerundio y el ícono a `cargando`; `PG.idle(btn)` lo revierte. Úsalo en todos los botones que llaman al servidor.

### Migración

Reemplaza en todas las plantillas y JS: `btn--primary` → `btn-primary`, `btn--quiet` / `btn-ghost` / `btn--ghost` → `btn-light border` o `btn-link` según el caso, `btn--danger` / `btn-danger` → `btn-st-evacuar` solo donde aplique, `btn--lg` → `btn-lg`, `btn--block` → `w-100`, `icon-btn` → `btn-icon`.

**Criterios:** `grep -rnE "btn--|btn-ghost|btn-danger|icon-btn" app` vacío. Los botones responden al pasar el puntero y al presionar. Todos los botones de solo ícono tienen `aria-label`.

## Tarea 2: Estados de gas

### Insignia

```jinja
{% macro status_badge(level, size="md") -%}
{% set k = level|status_key %}
<span class="st-badge st-badge--{{ k }}{% if size == 'lg' %} st-badge--lg{% endif %}">
  {{ icon("st_" ~ k, 16 if size != 'lg' else 20) }}<span>{{ k|status_word }}</span>
</span>
{%- endmacro %}
```

```css
.st-badge { display: inline-flex; align-items: center; gap: .375rem; padding: .25rem .625rem; border-radius: var(--r-chip);
  font-weight: 600; font-size: var(--fs-small); background: var(--st-bg); color: var(--st-ink); box-shadow: inset 0 0 0 1px var(--st-line); }
.st-badge .bi { color: var(--st-solid); }
.st-badge--normal   { --st-bg: var(--st-normal-soft);   --st-ink: var(--st-normal-ink);   --st-solid: var(--st-normal);   --st-line: color-mix(in srgb, var(--st-normal) 25%, transparent); }
/* Repetir para vigilar, actuar, evacuar, sin_datos */
.st-badge--evacuar { background: var(--st-evacuar); color: #fff; } .st-badge--evacuar .bi { color: #fff; }
.st-badge--lg { padding: .4rem .9rem; font-size: var(--fs-body); }
```

### Punto de estado (mapa y listas)

`.st-dot` de 14 px con anillo de 3 px del color suave y el ícono a 10 px dentro. Evacuar y Actuar ya tienen un halo que pulsa (plan 05).

### Franja de estado general (`status_banner`)

Panel de ancho completo con:
- barra izquierda de 6 px del color del peor estado,
- mosaico de ícono del estado (56 px),
- título en `--fs-display` («Todo normal en la mina», «Dos zonas necesitan atención»),
- frase con dónde y qué,
- hora y fecha a la derecha,
- fondo blanco si es Normal, fondo suave del estado si es Vigilar o peor.

`role="status"` y `aria-live="polite"`; si es Evacuar, `role="alert"`.

**Criterios:** en `/_componentes` se ven los cinco estados como insignia, punto y franja, en claro y noche, y se distinguen en escala de grises.

## Tarea 3: Tarjetas, cifras y listas

- **Tarjeta de Vigía** = `card border-0 shadow-sm card-vigia` con `border-radius: var(--r-panel)`, encabezado `card-header bg-transparent border-0` con título `h2` y acción a la derecha. **Prohibido** anidar `.card` dentro de `.card` (prueba con BeautifulSoup sobre las plantillas renderizadas).
- **Tarjeta interactiva** (zona, aviso, informe): `card-vigia card-interactive` con `stretched-link`; al pasar el puntero sube 2 px y pasa a `--shadow-2` (plan 05 agrega inclinación 3D).
- **Cifra (KPI)**: macro `kpi(value, label, delta=none, help=none, icon_name=none)`. Valor en `--fs-read-l` Condensed, etiqueta arriba en `--fs-small`, comparación debajo («2 menos que ayer») con flecha `bi-arrow-down-short`/`up-short` en `--text-2` (no verde ni rojo).
- **Lista de avisos**: `list-group list-group-flush` con `list-group-item` por aviso, barra lateral del estado, insignia, título, frase, hora relativa y botones.
- **Tabla de gases** (sensor y zona): `table table-hover align-middle mb-0` dentro de `.table-responsive`; columna de lectura en Condensed con `tnum` alineada a la derecha; minigráfico de 80 × 24 px; insignia de estado en la última columna.

## Tarea 4: Formularios

- Etiqueta siempre visible encima (`form-label`), ayuda debajo (`form-text`), error con `is-invalid` + `invalid-feedback` y `aria-describedby`.
- Campos de 44 px de alto (`form-control-lg` en Ingresar).
- Grupos de opciones como **tarjetas seleccionables** (`btn-check` + `btn btn-outline-primary` o tarjetas con `form-check-input` oculto) en Informes y en filtros de nivel.
- Filtros de Avisos: una fila de `form-select` + `btn-group` de niveles con `btn-check`, que envía con htmx al cambiar.
- Fechas: `input type="date"` con atajos («Hoy», «7 días», «30 días») como `btn-group`.
- Contraseña: `input-group` con botón «Mostrar» (`aria-pressed`).
- Subida de archivos (Cargar datos): zona de arrastre grande con borde punteado `--border-field`, ícono `cargar`, texto «Arrastra aquí el archivo del detector o elígelo», y `progress` con etapas.

## Tarea 5: Diálogos, menús, avisos emergentes y navegación

| Necesidad | Componente Bootstrap | Notas |
|---|---|---|
| Confirmar cerrar aviso, cambiar límite | `modal` (`modal-dialog-centered`) | Foco inicial en el botón seguro («Cancelar»); en Evacuar, nota obligatoria |
| Inactividad | `modal` con cuenta regresiva | Reemplaza `window.confirm` |
| Bienvenida y recorrido | `modal` + `popover` anclado | Plan 06 |
| Menú en móvil y tableta | `offcanvas-start` | Reemplaza `setRail()` de `app.js` |
| Asistente «Preguntar» | `offcanvas-end` | Reemplaza el panel propio |
| Mensajes de éxito | `toast` en `toast-container position-fixed bottom-0 end-0 p-3` | 4 s, `role="status"` |
| Menú de cuenta | `dropdown` en el pie del riel | Mi cuenta, Tema, Salir |
| Pestañas (Avisos: Abiertos, Vistos, Cerrados) | `nav nav-pills` con contador `badge rounded-pill` | |
| Migas | `breadcrumb` | Plan 06 |
| Paginación | `pagination` | «Anteriores / Siguientes» y «Página 2 de 5» |
| Ayuda por pantalla | `accordion` en `/ayuda` | |
| Explicación corta de un término | `tooltip` / `popover` | Reinicializar tras htmx (plan 01) |
| Carga de fragmentos | Esqueletos propios (`.skeleton`) | No `spinner` a pantalla completa |

Borra los `<dialog>` propios y su CSS cuando cada uno esté migrado.

## Tarea 6: Catálogo de componentes

Rehaz `app/templates/_componentes.html` (ruta `/_componentes`, solo con `ENVIRONMENT=local`) con una sección por componente de este plan, en claro y noche lado a lado. Es la referencia visual para revisar y para la tesis.

## Criterios de aceptación

- [ ] Todos los botones usan la jerarquía de la tarea 1; solo hay una acción principal por pantalla.
- [ ] Los estados se ven igual en insignia, punto, franja, tabla y lista.
- [ ] No hay tarjetas anidadas.
- [ ] Todos los formularios muestran errores bajo el campo con `invalid-feedback`.
- [ ] No queda ningún `<dialog>` propio ni `window.confirm`.
- [ ] `/_componentes` muestra el catálogo completo en claro y noche.

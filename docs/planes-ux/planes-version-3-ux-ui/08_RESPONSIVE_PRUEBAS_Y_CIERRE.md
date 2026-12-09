# Plan 08: responsive sin desbordes, accesibilidad, pendientes de v2 y cierre

> **Para Cursor.** Este plan va al final, pero sus reglas de responsive aplican desde el plan 04. Aquí están las reglas CSS anti-desborde, la prueba automática a 3 anchos, la accesibilidad, los pendientes de v2 y los criterios para dar por terminada la v3.

## Parte A. Responsive y "que nada se salga de las tarjetas"

### A1. Puntos de quiebre (los de Bootstrap, sin inventar otros)

| Ancho | Diseño |
|-------|--------|
| < 576 px (móvil) | Una columna. Barra inferior. Modales a pantalla completa. Tablas convertidas en tarjetas o con desplazamiento horizontal propio. Botones de 44 px de alto |
| 576–991 px (tableta) | Dos columnas en rejillas de tarjetas. Barra inferior. Cinta oculta (menú "Más") |
| ≥ 992 px | Cinta lateral (contraíble). Rejillas de 3–4 columnas |
| ≥ 1400 px | Ancho máximo del contenido de 1.320 px, centrado |

### A2. Reglas CSS anti-desborde (en `layout.css`, globales)

```css
/* 1. Los hijos de flex y grid pueden encoger (causa n.º 1 de desbordes) */
.card, .card-body, .row > *, .d-flex > *, .kpi, .metric, .page-head > * { min-width: 0; }

/* 2. Texto largo: seriales, correos, nombres de archivo, URL */
.card, .modal-body, .toast, td, th, .kpi__label, .ask__bubble { overflow-wrap: anywhere; }
.serial, .mono, code { word-break: break-all; }

/* 3. Medios y gráficos nunca más anchos que su tarjeta */
img, svg, video, canvas { max-width: 100%; height: auto; }
[data-chart], .mine3d { width: 100%; min-width: 0; }

/* 4. Tablas: desplazamiento propio, nunca de la página */
.table-responsive { overflow-x: auto; -webkit-overflow-scrolling: touch; }
.table-vigia td.num, .table-vigia th.num { white-space: nowrap; }

/* 5. Cifras grandes que se ajustan */
.kpi__value { font-size: clamp(1.5rem, 1.1rem + 1.6vw, 2.5rem); }

/* 6. Grupos de botones y filtros que se envuelven */
.btn-group, .filter-bar, .page-head__actions { flex-wrap: wrap; gap: var(--sp-2); }

/* 7. La página nunca desplaza en horizontal */
html, body { overflow-x: clip; }
```

La regla 7 es una red de seguridad, no una solución: la prueba A4 mide **antes** de aplicarla (desactívala con la clase `.qa-no-clip` en `<html>` durante la prueba).

### A3. Tablas en móvil

- **Tablas de pocas columnas** (≤ 4): se quedan como tabla.
- **Tablas de muchas columnas** (avisos, lecturas, personas, laboratorio): por debajo de 576 px se muestran como tarjetas apiladas.
  - El macro `data_table` agrega `data-label` a cada `td`.
  - Con CSS, `td::before { content: attr(data-label) }` y `display: grid; grid-template-columns: 40% 1fr`.
- **Tabla de Hoy:** el acordeón por zona hace que cada fila sea "Gas · Ahora / Límite · Estado" en dos líneas.

### A4. Prueba automática: `tests/e2e/test_desborde.py`

Recorre las rutas de la lista de control del plan 04 (con el rol adecuado) a **390, 768 y 1440 px** y falla si:

- la página desplaza en horizontal (`scrollWidth > clientWidth + 1` en `documentElement`);
- algún hijo visible de `.card`, `.modal-body`, `.kpi`, `.toast` o `.ask__bubble` se sale por la derecha más de 2 px, sin contar los que están dentro de `.table-responsive`;
- algún botón o enlace de la barra inferior tapa contenido interactivo (el último elemento enfocable de `main` debe quedar por encima de la barra al desplazar hasta abajo);
- algún objetivo táctil mide menos de 44 × 44 px a 390 px (botones, enlaces de menú, chips clicables).

```js
() => {
  const out = [];
  const W = document.documentElement;
  if (W.scrollWidth > W.clientWidth + 1) out.push({ tipo: "pagina", sw: W.scrollWidth, cw: W.clientWidth });
  document.querySelectorAll(".card, .modal-body, .kpi, .toast, .ask__bubble").forEach((c) => {
    if (!c.offsetParent) return;
    const p = c.getBoundingClientRect();
    c.querySelectorAll("*").forEach((e) => {
      if (!e.offsetParent || e.closest(".table-responsive")) return;
      const r = e.getBoundingClientRect();
      if (r.right > p.right + 2) out.push({ tipo: "tarjeta", tarjeta: c.className, hijo: e.tagName + "." + e.className, texto: (e.textContent || "").trim().slice(0, 40) });
    });
  });
  return out.slice(0, 30);
}
```

Guarda una captura de cada combinación de ruta y ancho en `tests/artifacts/capturas/<ancho>/<ruta>.png`, para revisar a ojo las 3 × 30 capturas antes de cerrar.

**Hallazgo del diagnóstico que esta prueba debe atrapar:** en `/resumen`, a 1440 px, las 4 tarjetas KPI miden 45 px de ancho y la etiqueta (`span.kpi__label`) mide 66–68 px, así que se sale de la tarjeta (B13).

## Parte B. Accesibilidad (WCAG 2.1 AA)

1. **`tests/e2e/test_a11y.py` (pendiente de v2):** reemplaza el actual por uno que inyecte `axe-core`.
   - Agrega `app/static/vendor/axe/axe.min.js` **solo para pruebas**: cárgalo con `page.add_script_tag(path=...)` desde `tests/vendor/axe.min.js`, no desde la app.
   - Recorre las mismas rutas a 1440 y 390 px.
   - Falla si hay violaciones `serious` o `critical`.
   - Reglas que deben pasar sí o sí: `color-contrast`, `button-name`, `link-name`, `label`, `aria-*`, `region`, `heading-order`, `image-alt`, `target-size`.
2. **Foco visible** en todo elemento interactivo: anillo de 2 px en `--focus` con 2 px de separación, y nunca `outline: none` sin reemplazo.
3. **Estados de gas:** siempre icono + palabra; el color nunca va solo.
4. **Movimiento:** `prefers-reduced-motion` desactiva el pulso de Evacuar en 3D, la rotación, la animación del spinner (la sustituye el texto) y las entradas de modales.
5. **Lectores de pantalla:**
   - Las regiones htmx tienen `aria-live="polite"`.
   - Los avisos nuevos de nivel Actuar o Evacuar se anuncian en una región `aria-live="assertive"` única en `base.html`.

## Parte C. Pendientes de v2 que se cierran aquí

| # | Pendiente | Qué hacer |
|---|-----------|-----------|
| 1 | `test_barrido_rutas.py` | Hecho en el plan 01. Confirmar que corre en la suite |
| 2 | `test_a11y.py` ampliado | Parte B |
| 3 | **Sonido y vibración** de avisos críticos | En Mi cuenta: "Sonido para avisos Actuar ya y Evacuar" (apagado por defecto en estaciones personales; encendido por defecto en la sala). Usa un archivo local `app/static/audio/aviso-critico.ogg` (tono de 2 s, generado o con licencia libre, citado en `VERSIONS.md`), que solo suena tras una interacción del usuario (política de autoplay). Además, `navigator.vibrate([300, 150, 300])` en móvil. Nunca suena por Vigilar |
| 4 | Página "De un vistazo" en el PDF | Plan 06 A2 |
| 5 | Limpieza | Borrar las ilustraciones de 403/404/500 (`templates/illustrations/` si nadie más las usa), `login-hero.svg`, `sprite.svg` de Lucide, los TTF de Atkinson y `base.css` si sus reglas ya están en `layout.css` o `components.css`. Confirmar cada archivo con `grep -rn` antes de borrarlo. Borrar `docs/planes-ux/` (v2) **solo** cuando la v3 esté terminada |
| 6 | WebP | Convierte a WebP las imágenes de mapa de bits que queden (capturas del manual en `docs/manual/img/` servidas por `/ayuda-img/`), usando `<picture>` con respaldo PNG |
| 7 | `style="` en línea (unos 17) y cadenas sueltas ("Descargar informe", "sensores") | La guardia del plan 02 las detecta. Muévelas a clases y a `copy.py` |
| 8 | Dependencias de Python | Actualiza `requirements*.txt` a las últimas versiones estables compatibles (FastAPI, Starlette, SQLAlchemy, Alembic, Pydantic, Jinja2, ReportLab, openpyxl, pandas). Agrega `pytest-playwright` y `pypdfium2` a `requirements-dev.txt`. Corre la suite completa después de cada salto mayor |

## Parte D. Revisión final con personas (opcional pero recomendada para la tesis)

- 5 tareas cronometradas con 3–5 personas (un operador, un supervisor, gerencia):
  1. "¿Hay algo que requiera acción ahora?"
  2. "Cierra el aviso de Actuar ya con una nota."
  3. "Descarga el informe de avisos del mes pasado."
  4. "¿Cuál fue el pico de CO la semana con datos?" (Tablero)
  5. "Pregúntale al asistente cómo se cierra un aviso."
- Cuestionario SUS (10 preguntas) al final. Meta: SUS ≥ 75.
- Guarda los resultados en `docs/evaluacion-ux/`. Sirven como evidencia del OE4 (interfaz).

## Parte E. Criterios para cerrar la v3

**Pruebas:**

- [ ] `pytest` completo en verde, incluyendo `tests/guards`, `tests/integration` y `tests/e2e` (con la app corriendo y `E2E_BASE_URL`).
- [ ] Barrido: 0 respuestas ≥ 400 en enlaces visibles, 0 errores de consola y 0 botones muertos para los 6 roles.
- [ ] Desborde: 0 a 390, 768 y 1440 px.
- [ ] axe: 0 violaciones `serious` o `critical`.

**Diseño:**

- [ ] Todas las vistas de la lista del plan 04 están marcadas.
- [ ] Botones verdes, Lora en títulos, radios ≤ 4 px y ningún `style=` (guardias del plan 02).
- [ ] Cargando en pantallas, botones y descargas (plan 03).
- [ ] Los 8 modales funcionan.

**Funciones:**

- [ ] Tablero con filtros por fecha y últimos datos por defecto (plan 05).
- [ ] PDF y Excel nuevos (plan 06).
- [ ] El asistente está en el menú y funciona, o explica qué falta (plan 07).
- [ ] Sin "nan" ni minutos crudos en ningún lugar.

**Documentación:**

- [ ] `documentacion/ESTADO_INTEGRAL_DEL_PROYECTO.md` actualizado con lo hecho en la v3.
- [ ] Capturas en `tests/artifacts/capturas/`.

## Script de apoyo: capturas y diagnóstico local

`scripts/qa_capturas.py` (nuevo) reutiliza las funciones de `test_desborde.py`. Recibe `--rol`, `--anchos 390,768,1440` y `--salida` y sirve para revisar a mano sin correr toda la suite:

```bash
python scripts/qa_capturas.py --rol admin --anchos 390,1440 --salida tests/artifacts/capturas
```

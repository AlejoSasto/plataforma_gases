# Plan 03: componentes, estados de carga y modales estratégicos

> **Para Cursor.** Primero ajusta los componentes base (macros Jinja en `app/templates/components/macros.html` y estilos en `components.css`). Luego agrega el sistema de "Cargando…" y los 8 modales. Todo el texto nuevo va a `copy.py`. Todo el JS va en archivos de `app/static/js/`, sin scripts en línea.

## Parte A. Componentes base

| Componente | Macro | Reglas |
|------------|-------|--------|
| Tarjeta | `card(title, action=None, help=None)` | Borde 1 px `--border`, radio 4 px, `--shadow-1`, relleno `--sp-5`. Título en Lora h3. Acción a la derecha del título. `min-width: 0` siempre (evita desbordes). |
| KPI | `kpi(label, value, unit=None, hint=None, modal=None)` | Etiqueta Plex 13 px arriba, cifra Lora 600 de 40 px, unidad Plex 15 px y pista de una línea. Si `modal`, un botón "i" abre el modal de explicación (M4). |
| Fila de cifras | `metric_row(items)` | Muestra solo las cifras que existen. Si ninguna existe, no pinta nada (corrige B11). |
| Chip de estado | `status_chip(level, explain=True)` | Icono + palabra, fondo suave del estado, radio 4 px. Con `explain`, el chip es un `<button>` que abre M2. |
| Tabla | `data_table(...)` | Dentro de `.table-responsive`. Cabecera fija (`position: sticky`) en tablas de más de 10 filas. Cifras a la derecha. Paginación o "Ver más" a partir de 25 filas. |
| Barra de filtros | `filter_bar(...)` | Una sola línea en escritorio. En móvil se pliega en un botón "Filtros (n)" que abre un offcanvas inferior. Siempre muestra los filtros activos como chips quitables. |
| Estado vacío | `empty_state(...)` | Icono de 32 px, título, una frase y **una acción**. Sin ilustraciones grandes. |
| Toast | `PG.toast(texto, tipo)` | Esquina inferior derecha (inferior centrada en móvil, por encima de la barra inferior). 4 px de radio. `role="status"`, o `alert` en errores. |

Elimina variantes duplicadas: `partials/_kpi_card.html` y `partials/_risk_badge.html` pasan a usar los macros de arriba. Borra los parciales cuando nadie los incluya.

## Parte B. Estados de carga ("Cargando…")

Alejo los pidió en tres momentos: al entrar a cada pantalla, al descargar un reporte y al pulsar un botón. También cubrimos gráficos, 3D y fragmentos htmx.

Crea `app/static/js/loading.js` (se carga en `base.html` después de `app.js`) y `app/static/css/loading.css`.

### B1. Al cambiar de pantalla: barra de progreso superior

- Una barra de 3 px color `--accent`, fija arriba del todo (`#page-progress`).
- Aparece al pulsar cualquier enlace interno (`a[href^="/"]`, sin `download`, sin `target`, sin teclas modificadoras) y al enviar formularios GET de filtros.
- Avanza de forma indeterminada (20 % → 60 % → 85 %) y se completa con `pageshow`.
- Si la página tarda más de 600 ms, `main` recibe `aria-busy="true"` y el contenido actual se atenúa (`opacity: .55`, sin animación si `prefers-reduced-motion`).
- Al volver con el botón "Atrás" (bfcache), el evento `pageshow` la oculta.

```js
// loading.js (extracto)
(function () {
  const bar = document.getElementById("page-progress");
  function start() {
    if (!bar) return;
    bar.hidden = false; bar.dataset.state = "run";
    setTimeout(() => document.querySelector("main")?.setAttribute("aria-busy", "true"), 600);
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href^='/']");
    if (!a || a.hasAttribute("download") || a.target || e.metaKey || e.ctrlKey || e.shiftKey) return;
    if (a.getAttribute("href").match(/\.(pdf|xlsx)$|\/descargar/)) return; // las descargas van por B3
    start();
  });
  document.addEventListener("submit", (e) => { if ((e.target.method || "get").toLowerCase() === "get") start(); });
  window.addEventListener("pageshow", () => {
    if (!bar) return;
    bar.dataset.state = "done";
    setTimeout(() => { bar.hidden = true; }, 250);
    document.querySelector("main")?.removeAttribute("aria-busy");
  });
})();
```

En `base.html`, como primer hijo de `body`: `<div id="page-progress" class="page-progress" hidden aria-hidden="true"></div>`.

### B2. Al pulsar un botón: botón ocupado

- `PG.busy(btn, texto)` ya existe. Amplíalo así:
  - agrega un spinner de 16 px (`.spinner-border.spinner-border-sm`) a la izquierda;
  - cambia el texto a `texto` (de `copy.BUSY`);
  - fija `disabled` y `aria-busy="true"`;
  - **conserva el ancho** del botón (`min-width` igual al ancho original, para que nada salte).
- `PG.idle(btn)` lo restaura. Si la acción dura menos de 400 ms, el estado ocupado se mantiene hasta cumplir 400 ms, para evitar el parpadeo.
- **Automático para htmx:**
  - En `htmx:beforeRequest`, si `evt.detail.elt` es un botón o un formulario con botón de envío, llama a `PG.busy` con el texto de `data-busy` (o `copy.BUSY.loading`).
  - En `htmx:afterRequest`, llama a `PG.idle`.
- **Automático para formularios normales:** en `submit`, el `submitter` pasa a ocupado.
- **Regla:** todo botón que llame al servidor tiene `data-busy="saving|sending|closing|acknowledging|preparing_report|uploading|signing_in|training|generating"`. Agrega a `copy.BUSY`:
  - `"training": "Entrenando modelo…"`
  - `"generating": "Generando…"`
  - `"filtering": "Aplicando filtros…"`
  - `"thinking": "Pensando…"`

### B3. Al descargar un informe (PDF o Excel)

Crea `PG.download(url, {nombre, busy, method="GET", body=null, btn})`:

1. Pone el botón en estado ocupado ("Preparando informe…").
2. Muestra un toast persistente con barra de progreso: "Preparando informe…", luego "Descargando… 45 %". Usa `Content-Length` si viene; si no, la barra es indeterminada.
3. Hace `fetch` con `credentials: "same-origin"` y el CSRF. Lee el cuerpo como stream para medir progreso y arma un `Blob`.
4. Descarga con `URL.createObjectURL` + `<a download>` temporal y revoca la URL.
5. Cambia el toast a "Informe listo: *nombre.pdf*" con el botón "Abrir" (solo PDF, abre la URL del blob en otra pestaña). El toast se cierra solo a los 6 s.
6. Si hay error, el toast muestra el mensaje del servidor (`PG.ApiError`) y el botón "Reintentar".

En Informes, Resumen, detalle de aviso, Laboratorio y el asistente, **todo** botón o enlace de descarga usa `data-download` y queda manejado por delegación:

```html
<button class="btn btn-primary" type="button" data-download="/api/reports/{{ r.id }}/descargar" data-nombre="{{ r.filename }}" data-busy="preparing_report">{{ icon("descargar") }} {{ copy.REPORTS_UI.download_pdf }}</button>
```

Si el servidor genera el informe en un paso aparte (POST y luego GET), `PG.download` acepta `method: "POST"` y sigue la URL de `Location` o el `download_url` del JSON.

### B4. Regiones htmx (fragmentos que se recargan)

- **Primera carga** (región vacía): esqueleto con la forma real del contenido. Usa `.skeleton--line` ×3 para listas, `.skeleton--block` para gráficos y `.skeleton--kpi` (nuevo, 96 px) para cifras.
- **Recarga con contenido** (`hx-trigger every Ns`): **no** se muestra esqueleto. Solo un punto discreto "Actualizando" junto al título de la tarjeta, y solo si tarda más de 800 ms. Así el sondeo cada 15 s no hace parpadear la pantalla.
- **Filtros** (cambio iniciado por el usuario): la región se atenúa y muestra un spinner centrado si tarda más de 300 ms.
- Todas las regiones htmx llevan `aria-busy` mientras cargan.

### B5. Gráficos y 3D

- **ECharts:** `chart.showLoading("default", { text: PG.t("BUSY.loading"), color: token("--accent"), textColor: token("--text-2"), maskColor: "rgba(243,246,244,.7)" })` antes de pedir datos, y `hideLoading()` al pintar. Si la respuesta no trae datos, muestra el estado vacío dentro del gráfico, no un eje vacío.
- **Mina 3D:** mientras se descarga Three y los datos, se ve un panel con `curvas-nivel.svg` animadas muy lento (desplazamiento de 20 s; estático si `reduced-motion`) y el texto "Cargando la mina…". Si WebGL no está disponible o falla, se muestra la vista 2D de zonas (plan 05), nunca un panel negro.

### B6. Pruebas: `tests/e2e/test_cargando.py`

- Ralentiza la red con `page.route("**/fragmentos/**", lambda r: (time.sleep(1), r.continue_()))`. Al pulsar un filtro, la región tiene `aria-busy="true"` y luego no.
- Al pulsar "Descargar PDF" en Informes: el botón queda `disabled` con spinner, aparece un toast con `role="status"` y luego `page.expect_download()` se cumple.
- Al hacer clic en un enlace del menú, `#page-progress` pasa a visible.
- Guardia estática: todo `<button>` con `hx-post|hx-put|hx-delete|data-action|data-download` tiene `data-busy` (`tests/guards/test_data_busy.py`).

## Parte C. Modales estratégicos

**Criterio:** un modal sirve para **ampliar información sin perder el lugar**, o para **confirmar algo que no se puede deshacer**. Nunca para formularios largos (esos van en página) ni para avisos críticos de gas (esos van en la franja de alerta y en el panel de avisos, no se pueden ocultar con un clic).

| Id | Modal | Dónde se abre | Contenido | Carga |
|----|-------|---------------|-----------|-------|
| M1 | **Vista rápida del aviso** | Clic en una tarjeta o fila de aviso (Hoy, Avisos, zona, 3D) | Chip de nivel, gas, zona y equipo, hora. Cifras: ahora, límite y en 10 min. Mini gráfico de los últimos 60 min con la línea del límite. "Qué hacer" y "Por qué avisamos". Botones "Ya lo vi" y "Cerrar aviso" (este pide nota, M8), más el enlace "Ver detalle completo" | `hx-get="/fragmentos/avisos/{id}/rapido"` |
| M2 | **¿Qué significa este nivel?** | Cualquier chip de estado (Normal, Vigilar, Actuar ya, Evacuar, Sin datos) | Qué significa, a partir de qué valor se activa para cada gas (tabla corta desde `normative_thresholds`), qué hacer según el protocolo y quién debe actuar | `hx-get="/fragmentos/niveles/{nivel}"` |
| M3 | **Ficha del equipo** | Pin del 3D, fila de la tabla de Hoy, tarjeta de zona | Nombre del equipo y serial (en Mono), zona, estado por gas en una lista compacta, última lectura y su antigüedad, mini gráfico de 24 h del gas peor y botones "Ver historial" y "Ver avisos de este equipo" | `hx-get="/fragmentos/equipos/{id}/ficha"` |
| M4 | **Cómo leemos esta cifra** | Botón "i" de los KPI de Confiabilidad, Resumen y Laboratorio | Explicación en lenguaje simple de recall, precisión, F1, anticipación y tiempo hasta cerrar, con la meta de la tesis (recall ≥ 95 %, precisión ≥ 90 %, F1 ≥ 0,92, anticipación de 5–10 min) y si se cumple hoy | Contenido estático de `copy.METRIC_HELP[clave]` |
| M5 | **Vista previa del informe** | "Vista previa" en Informes y en el asistente | Primera página del informe en HTML (cifras clave y gráficos), periodo y tipo. Botones "Descargar PDF" y "Descargar Excel" con B3 | `hx-get="/fragmentos/informes/previa?..."` dentro del modal (modal grande, `modal-xl`; pantalla completa en móvil) |
| M6 | **¿Qué hago si no llegan datos?** | Botón de la franja de frescura | Pasos de revisión (conexión, gateway, carga manual), última lectura por zona y enlace a "Cargar datos" según permisos | Estático + lista breve por htmx |
| M7 | **Sobre este gas** | Nombre del gas en tablas, gráficos y fichas | Qué es (CO, H₂S, NO₂, CH₄, O₂, etc.), efecto en la salud, límites usados por Vigía y su fuente normativa, y unidad | Estático: `copy.GAS_INFO[codigo]` |
| M8 | **Confirmación** | Cerrar aviso, eliminar persona, revocar sesión, eliminar contacto, desactivar pantalla de sala | Pregunta en verbo ("¿Cerrar este aviso?"), consecuencia en una línea y, si aplica, campo obligatorio "Qué se hizo" (cerrar aviso). Botones "Cancelar" y la acción con el mismo verbo ("Cerrar aviso") | Plantilla única `components/confirm_modal.html` + `data-confirm` |

### Implementación

1. **Un solo contenedor** en `base.html`: `<div class="modal fade" id="vg-modal" tabindex="-1" aria-hidden="true"><div class="modal-dialog modal-dialog-scrollable modal-dialog-centered"><div class="modal-content" id="vg-modal-content"></div></div></div>`.
2. **Disparador genérico:** `data-modal="/fragmentos/..."` y `data-modal-size="lg|xl"`. Lo maneja `app/static/js/modals.js` por delegación:
   - pone el esqueleto (B4);
   - abre el modal;
   - hace `htmx.ajax("GET", url, {target: "#vg-modal-content"})`;
   - al cerrar, devuelve el foco al disparador.
3. Cada fragmento devuelve `modal-header` (título en Lora h2, botón cerrar), `modal-body` y `modal-footer` con un máximo de 2 botones. El principal es verde.
4. **Móvil (< 576 px):** `modal-fullscreen-sm-down`.
5. **Enlace profundo:** los modales M1 y M3 actualizan `history.replaceState` con `?ver=aviso-12` o `?ver=equipo-3`. Al cargar una página con ese parámetro se abren solos, así que el enlace se puede compartir por chat.
6. **Accesibilidad:** foco atrapado (Bootstrap), `aria-labelledby` al título y `Esc` cierra. M8 pone el foco inicial en "Cancelar".
7. Rutas nuevas en `app/modules/dashboard/ui_router.py` (o un `fragments_router.py` nuevo):
   - `/fragmentos/avisos/{id}/rapido`
   - `/fragmentos/niveles/{nivel}`
   - `/fragmentos/equipos/{id}/ficha`
   - `/fragmentos/sin-datos`
   - `/fragmentos/gases/{codigo}`

   Todas respetan el alcance del usuario (`visible_sensor_ids`) y devuelven 404 si no tiene acceso.
8. **El modal de bienvenida existente se queda**, pero solo se muestra una vez por usuario (guárdalo en servidor, en `users.preferences.tour_seen`, no solo en `localStorage`).

### Pruebas: `tests/e2e/test_modales.py`

- Para M1, M2, M3, M4, M5 y M7: el disparador existe en la pantalla indicada, el modal se abre, el título no está vacío, no hay errores de consola, `Esc` cierra y el foco vuelve al disparador.
- M8: "Cerrar aviso" sin nota no envía (el campo queda `aria-invalid`); con nota, cierra y muestra el toast "Aviso cerrado".
- A 390 px, el modal ocupa la pantalla completa y nada se desborda (reutiliza la función de desborde del plan 08).

## Criterios de aceptación

- [ ] Todo botón que llama al servidor muestra spinner y texto de carga, y no se puede pulsar dos veces.
- [ ] Toda descarga muestra un toast con progreso y termina en "Informe listo".
- [ ] Cambiar de pantalla muestra la barra superior.
- [ ] El sondeo de Hoy no parpadea.
- [ ] Los 8 modales funcionan con teclado y en móvil.

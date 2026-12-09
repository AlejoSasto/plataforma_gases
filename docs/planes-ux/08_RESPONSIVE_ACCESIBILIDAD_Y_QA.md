# Plan 27.8: Barrido de fallos, responsive, accesibilidad y verificación final

> Para el modo agente de Cursor. La **Parte A (barrido de fallos)** se ejecuta **primero**, antes de cualquier cambio visual (lo indica el paso 0 del plan 01). Las Partes B a E se ejecutan al final, después del plan 07.
> Reglas de siempre: textos solo desde `app/shared/copy.py`; colores solo desde `tokens.css`; nada de CDN; nada de scripts en línea (la CSP es `script-src 'self'`); nunca `Base.metadata.create_all`.

## Objetivo

1. Que ningún botón ni enlace de Vigía termine en error o en una ruta que no existe, y que si algo falla la persona vea qué pasó y qué hacer.
2. Que funcione igual de bien en el computador de la oficina, la tableta del supervisor en bocamina, el celular y la pantalla de la sala.
3. Que cumpla WCAG 2.1 AA y que las alertas de gas sigan siendo inequívocas para cualquier persona.

---

## Parte A. Barrido de fallos (hacer primero)

### A.1 Fallos encontrados en la revisión del código

| Id | Dónde | Qué pasa hoy | Arreglo |
|---|---|---|---|
| F1 | `app/templates/sites/list.html`, rutas `/zonas` y `/equipos` en `app/modules/dashboard/ui_router.py` (líneas ~194–195) | Las dos rutas pintan la misma plantilla con `instruments`. Cada fila enlaza a `/equipos/{{ item.id }}`, **ruta que no existe → 404**. «Zonas» muestra detectores, no zonas. | `/zonas` lista zonas (plan 07, sección 4) y cada tarjeta va a `/zonas/{id}`. La ficha de sensor vive en `/sensores/{id}` (crear la ruta si no existe, plantilla de la sección 6 del plan 07). `/equipos` y `/equipos/{id}` pasan a `_gone()` con 301 hacia `/zonas` y `/sensores/{id}`. |
| F2 | `app/static/js/app.js` líneas ~91–110 | Los botones `[data-ack]` («Ya lo vi») y `[data-resolve]` («Cerrar aviso») se enlazan **una sola vez** al cargar. Cuando htmx refresca la lista de avisos, los botones nuevos **no hacen nada**. Además no hay `try/catch`: si la API responde 403/409/500 el botón queda muerto y no se ve ningún mensaje; luego `location.reload()` borra cualquier contexto. | Delegación de eventos (código en A.2). Al terminar bien: toast «Aviso marcado como visto» y refresco solo del fragmento con `htmx.trigger("#avisos", "refresh")`, sin recargar la página. Al fallar: toast de error con el texto del catálogo y el botón vuelve a su estado normal. |
| F3 | `PG.api` en `app/static/js/app.js` líneas ~10–35 | Ante cualquier error lanza «Error de solicitud». Si no hay red, `fetch` lanza `TypeError` y nadie lo atrapa. | `PG.api` lanza `PG.ApiError` con `status`, `code` y `message` ya traducidos desde `copy.ERRORS` (401 → «Tu sesión terminó…», 403 → «No tienes permiso…», 404, 409, 422 con el detalle del campo, 5xx, sin conexión). Ver A.2. |
| F4 | `app/templates/base.html` líneas 14–21 | Script de tema **en línea**. La CSP `script-src 'self'` lo bloquea: el tema guardado no se aplica y la pantalla parpadea. | Mover a `app/static/js/theme-init.js`, cargado sin `defer` en `<head>` antes de las hojas de estilo (plan 02). |
| F5 | `app/static/js/pages/`: `alerts-detail.js`, `stakeholders.js`, `users.js`, `zoo.js`, `kiosk.js`, `sala.js` | Ninguno tiene `try/catch` alrededor de `PG.api`. Invitar persona, cambiar roles, desbloquear, desactivar, guardar contacto, borrar suscripción, promover modelo, generar informe de modelo y revocar pantalla fallan **en silencio**. | Envolver cada acción con el ayudante `PG.action()` de A.2 (botón ocupado, toast de éxito o de error, nunca silencio). |
| F6 | `ui_router.py`, función `_lab_page` (7 rutas del Laboratorio) | Siete rutas distintas pintan la misma plantilla genérica `laboratorio/resultados.html`; parecen la misma pantalla con otro título y varias no muestran datos. | Plan 07, sección 15: una sola pantalla `/laboratorio` con pestañas; las 7 rutas viejas pasan a `_gone()` con 301 a `/laboratorio?pestana=…`. |
| F7 | `/turno` → `operacion/turno.html` | La pantalla solo muestra la fecha; no tiene contenido real. | Plan 07, sección 8: versión mínima útil (resumen del turno: avisos abiertos y cerrados, máximos por gas y zona, quién marcó qué) o se quita del menú hasta tenerla. No dejar una pantalla vacía enlazada. |
| F8 | `app/static/js/pages/reports.js` (líneas ~40–65) y `app/modules/reports/generator.py` | Mensajes «No se pudo generar» sin causa ni salida; el Excel dice «Plataforma Gases» con el verde viejo `0E9F6E`. | Mensajes de `copy.ERRORS["report_*"]` con qué hacer (cambiar fechas, menos días, reintentar). Excel con la marca y colores del plan 07. |
| F9 | `app/static/js/pages/profile.js` línea ~30 | `loadSessions().catch(() => {})` traga el error: la lista de sesiones queda vacía sin explicación. | Mostrar el estado de error de la lista con botón «Reintentar» (patrón del plan 06, Parte B). |

> Si al ejecutar encuentras otro botón o enlace con el mismo problema, arréglalo con el mismo patrón y agrégalo a esta tabla como F10, F11…

### A.2 Código base para que ningún botón falle en silencio

En `app/static/js/app.js`:

```js
// 1) Errores con sentido
PG.ApiError = class extends Error {
  constructor(status, code, message) { super(message); this.status = status; this.code = code; }
};

PG.api = async function (url, opts = {}) {
  opts.headers = Object.assign({ "X-CSRF-Token": PG.csrf(), Accept: "application/json" }, opts.headers || {});
  if (opts.body && typeof opts.body === "object" && !(opts.body instanceof FormData)) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(opts.body);
  }
  let res;
  try {
    res = await fetch(url, opts);
  } catch (_) {
    throw new PG.ApiError(0, "offline", PG.t("errors.offline"));
  }
  const ct = res.headers.get("content-type") || "";
  const data = ct.includes("application/json") ? await res.json().catch(() => null) : null;
  if (!res.ok) {
    const code = (data && (data.code || data.error)) || String(res.status);
    const msg = (data && data.message) || PG.t(`errors.http_${res.status}`) || PG.t("errors.generic");
    if (res.status === 401) { window.location.href = "/ingresar?vencida=1"; }
    throw new PG.ApiError(res.status, code, msg);
  }
  return data;
};

// 2) Acción de botón: ocupado → éxito o error visible
PG.action = async function (btn, fn, okMessage) {
  if (btn.dataset.busy === "1") return;
  PG.busy(btn);
  try {
    const result = await fn();
    if (okMessage) PG.toast(okMessage, "ok");
    return result;
  } catch (err) {
    PG.toast(err.message || PG.t("errors.generic"), "error");
    throw err;
  } finally {
    PG.idle(btn);
  }
};

// 3) Delegación: funciona también con botones que llegan por htmx
document.addEventListener("click", (ev) => {
  const ack = ev.target.closest("[data-ack]");
  if (ack) {
    ev.preventDefault();
    PG.action(ack, () => PG.api(`/api/alerts/${ack.dataset.ack}/acknowledge`, { method: "POST", body: {} }),
      PG.t("alerts.ack_ok"))
      .then(() => PG.refresh(ack.closest("[data-refresh-target]")))
      .catch(() => {});
    return;
  }
  const res = ev.target.closest("[data-resolve]");
  if (res) {
    ev.preventDefault();
    const note = document.getElementById("resolve-note");
    PG.action(res, () => PG.api(`/api/alerts/${res.dataset.resolve}/resolve`,
      { method: "POST", body: { resolution_note: note ? note.value : null } }), PG.t("alerts.resolve_ok"))
      .then(() => PG.refresh(res.closest("[data-refresh-target]")))
      .catch(() => {});
  }
});

PG.refresh = function (el) {
  const target = el && el.dataset.refreshTarget;
  if (target && window.htmx) htmx.trigger(target, "refresh");
  else window.location.reload();
};
```

- `PG.t(clave)` lee el JSON `#vigia-copy` que ya inyecta `base.html` (añadir ahí las claves `errors.*` y `alerts.*_ok`; los textos viven en `copy.py`).
- `PG.toast(texto, tipo)` usa el Toast de Bootstrap del plan 04 (`role="status"` para ok, `role="alert"` para error).
- En el contenedor de la lista de avisos: `id="avisos" data-refresh-target="#avisos" hx-trigger="refresh, every 30s"`.
- Respuestas htmx con error: en `app.js`, escuchar `htmx:responseError` y `htmx:sendError` y mostrar el mismo toast (hoy un fragmento que falla deja la zona en blanco).
- Errores del servidor para htmx: si la petición trae `HX-Request`, los manejadores de 4xx/5xx devuelven un fragmento `partials/error_inline.html` en vez de la página completa.

### A.3 Prueba automática de rutas y botones (barrido)

Crear `tests/e2e/test_barrido_rutas.py` (Playwright + pytest, Chromium local) que, **por cada rol** (`operador`, `gerencia`, `analista`, `auditor`, `admin`), con los usuarios de prueba del fixture `seed_users`:

1. Ingresa por `/ingresar`.
2. Recorre en anchura desde `/` todos los `a[href]` internos, `[hx-get]` y `form[action]` (método GET), sin salir del dominio, hasta 300 URLs, ignorando `/salir` y descargas.
3. Por cada página: falla si la respuesta es ≥ 400 **salvo 403 esperado** según la matriz de permisos (`app/modules/roles_permissions`), si hay errores en la consola o si aparece texto `Traceback`, `Internal Server Error` o `{{`.
4. En las páginas con botones de acción (`[data-ack]`, `[data-resolve]`, `[data-action]`, `button[type=submit]` de formularios marcados `data-smoke`), hace clic en un entorno de datos de prueba y comprueba que aparece un toast (éxito o error con texto), nunca silencio.
5. Guarda un informe `tests/e2e/_out/barrido_<rol>.csv` con URL, estado, tiempo y errores.

Prueba unitaria complementaria `tests/integration/test_enlaces_validos.py` (sin navegador, corre en CI siempre):

- Recorre las plantillas con una expresión regular sobre `href="/…"`, `hx-get`, `hx-post`, `action` y las llamadas `PG.api("/…")` de `app/static/js/`.
- Normaliza `{{ … }}` y `${…}` a un parámetro y compara contra `app.routes` (incluyendo prefijos de routers).
- Falla si una URL no coincide con ninguna ruta. **Debe detectar F1 antes del arreglo** (escribe la prueba primero y comprueba que falla).

Guardia `tests/guards/test_no_silent_api.py`: falla si en `app/static/js/` hay un `await PG.api(` que no esté dentro de `PG.action(`, de un `try {` o seguido de `.catch(` que muestre algo (prohibido `.catch(() => {})`).

---

## Parte B. Responsive

Tres puntos de quiebre, declarados una vez en `tokens.css` como comentario y usados en un bloque por archivo. Equivalen a los de Bootstrap `sm/md/lg/xl` así: < 640 px usa clases sin sufijo, 640–1099 usa `md`, ≥ 1100 usa `xl` (con `--bs-breakpoint-xl: 1100px` sobrescrito en `vigia-bootstrap.css` si hace falta; no se recompila Sass).

| Nombre | Ancho | Dispositivo | Comportamiento |
|---|---|---|---|
| Móvil | < 640 px | Celular en bocamina | Una columna; menú en `offcanvas-start`; barra inferior con 4 destinos (Hoy, Avisos, Zonas, Más); botones de acción a ancho completo |
| Tableta | 640–1099 px | Tableta del supervisor | Riel colapsado a íconos de 72 px con `aria-label` y `title`; Hoy en una columna con los avisos arriba |
| Escritorio | ≥ 1100 px | Oficina y sala | Riel completo; Hoy en dos columnas `minmax(0,1fr) minmax(320px,380px)`; corte de mina 3D visible |

Patrones:

- **Hoy en móvil**: franja de estado → avisos abiertos → zonas como lista → gráfico de la zona elegida. El corte 3D se reemplaza por la lista de zonas por debajo de 640 px (ahorro de batería y datos).
- **Tablas**: en móvil, avisos, personas, contactos e informes pasan a tarjetas (`data_table(…, mobile="cards")` genera `td[data-label]`). Las lecturas de sensor quedan como tabla con desplazamiento horizontal dentro de `.table-responsive`.
- **Gráficos ECharts**: 220 px de alto en móvil, leyenda debajo, máximo 4 marcas en X, tooltip al tocar; `resize` con `ResizeObserver`.
- **Modales**: `modal-fullscreen-sm-down`.
- **Áreas seguras**: `env(safe-area-inset-bottom)` en barra inferior, toasts y modales.
- **Sala de control** (pantalla grande, ≥ 1600 px): tipografía con `clamp()`, sin riel, sin animaciones decorativas.

---

## Parte C. Accesibilidad (WCAG 2.1 AA)

| Criterio | Qué hacer | Dónde |
|---|---|---|
| 1.4.3 Contraste de texto | Solo los pares verificados de la paleta Páramo (plan 02) | `tokens.css` |
| 1.4.11 Contraste no textual | Bordes de campo `--border-field` (#738A80), íconos de estado ≥ 3:1, anillo de foco visible en claro y oscuro | `vigia-bootstrap.css` |
| 1.4.1 Uso del color | Estado = ícono propio + palabra + color; en gráficos, límites con etiqueta y estilo de línea distinto (punteada Vigilar, rayada Actuar, continua gruesa Evacuar) | macros, `charts.js` |
| 2.4.1 Saltar bloques | Enlace «Saltar al contenido» (`visually-hidden-focusable`) | `base.html` |
| 2.4.7 Foco visible | `:focus-visible` con `--bs-focus-ring-*` del tema en todo lo interactivo, incluidas tarjetas con inclinación 3D | `vigia-bootstrap.css` |
| 2.5.8 Tamaño de objetivo | Mínimo 44 × 44 px en móvil (botones, ítems de menú, `btn-icon`) | `components.css` |
| 1.3.1 Estructura | Un solo `h1` por página (lo da `page_header`); encabezados en orden; landmarks `header`, `nav`, `main`, `footer` | plantillas |
| 4.1.3 Mensajes de estado | Toasts `role="status"`; errores `role="alert"`; franja de estado `aria-live="polite"` que pasa a `assertive` en Evacuar | macros |
| 1.1.1 Alternativas | Gráficos con `role="img"` y `aria-label` con resumen en lenguaje claro + tabla equivalente `visually-hidden`; corte 3D con lista equivalente (plan 05) | `charts.js`, `mina3d.js` |
| 2.2.1 Tiempo ajustable | Aviso de fin de sesión con cuenta regresiva y «Seguir conectado» | `app.js` |
| 2.3.3 / 2.2.2 Movimiento | `prefers-reduced-motion` y `data-motion="reduce"` detienen inclinación, paralaje, rotación del 3D y esqueletos; `data-alert="on"` pausa toda animación decorativa | `motion.css` |
| 3.3.1 / 3.3.3 Errores de formulario | Mensaje bajo el campo (`invalid-feedback`), `aria-invalid`, `aria-describedby`, sugerencia de corrección | formularios |
| 1.4.10 Reflujo | Sin desplazamiento horizontal a 320 px, salvo tablas de lecturas | todo |
| 1.4.4 Cambio de tamaño | Usable con zoom al 200 % | todo |

### Sonido y vibración (seguridad del operario)

- Con un aviso nuevo de **Actuar ya** o **Evacuar**, en cualquier pantalla: sonido corto local (`app/static/audio/aviso-actuar.ogg`, `aviso-evacuar.ogg`, menos de 30 KB, licencia libre) si la persona lo activó en «Mi cuenta»; vibración en móvil (`navigator.vibrate([200,100,200])`); notificación del navegador si dio permiso.
- Los permisos se piden con un botón explícito («Activar avisos con sonido»), nunca al cargar.
- El sonido nunca es la única señal. Siempre lo acompaña la franja y el banner.
- Recordatorio en la interfaz (`copy.SUPPORT_NOTE`): Vigía es una herramienta de apoyo; no reemplaza el detector personal ni los procedimientos de evacuación de la mina.

---

## Parte D. Verificación final

### Automática

```bash
python scripts/verify.py --fast
pytest tests/integration/test_enlaces_validos.py tests/guards -v
pytest tests/unit/test_contrast.py tests/ui/test_plain_language.py -v
pytest tests/e2e/test_barrido_rutas.py tests/e2e/test_a11y.py tests/e2e/test_visual.py -v   # Playwright + Chromium
```

- `tests/e2e/test_a11y.py`: recorrer **todas** las vistas del inventario del plan 07 (no solo 9), a 1440 px y 390 px, en tema claro y oscuro; falla con cualquier violación `serious` o `critical` de axe (axe-core servido localmente desde `tests/e2e/vendor/axe.min.js`, nunca CDN).
- `tests/e2e/test_visual.py`: regenerar las capturas de referencia después del rediseño.
- CI (`.github/workflows`): en cada PR, `test_enlaces_validos.py`, guardias y humo de Ingresar + Hoy con axe; el barrido completo por rol, cada noche.

### Manual (20 minutos)

1. Recorre todo solo con teclado (Tab, Shift+Tab, Enter, Esc). El foco siempre se ve, también sobre tarjetas 3D.
2. NVDA en Hoy: anuncia el estado general, luego zonas y avisos.
3. DevTools → Rendering → Emulate vision deficiencies: Deuteranopia, Protanopia, Tritanopia y Achromatopsia. Los cinco niveles se distinguen (ícono, palabra y línea).
4. Zoom 200 % y ancho 320 px: no se pierde contenido.
5. Tableta con brillo al mínimo: franja y lecturas legibles a un brazo de distancia.
6. Desconecta la red: aparece «Sin conexión», la última información con su hora, y los botones muestran error en vez de quedarse quietos.
7. Por cada rol, pulsa cada botón de la pantalla «Hoy», «Avisos», ficha de aviso, «Personas» y «Contactos»: siempre hay respuesta visible.

### Prueba con usuarios (para la tesis, OE4)

3 a 5 personas, 5 tareas, tiempo y éxito sin ayuda, antes y después del rediseño:

1. «¿Está todo bien en la mina ahora?»
2. «¿Qué zona necesita atención y qué hay que hacer?»
3. «Marca que ya viste el aviso más grave.»
4. «Descarga el informe de avisos de la última semana.»
5. «Encuentra qué significa Vigilar» (operarios) o «cambia el límite de metano» (administración).

Cuestionario SUS al final (≥ 68 = por encima del promedio). Guardar resultados en `documentacion/pruebas_usabilidad/`.

---

## Parte E. Criterios de aceptación

- [ ] F1 a F9 corregidos; `test_enlaces_validos.py` pasa y antes del arreglo fallaba por F1.
- [ ] `test_barrido_rutas.py` pasa para los 5 roles: sin 404 ni 5xx, sin errores de consola, 403 solo donde la matriz lo espera.
- [ ] `test_no_silent_api.py` pasa: ningún `PG.api` sin manejo de error visible.
- [ ] «Ya lo vi» y «Cerrar aviso» funcionan después de 3 refrescos automáticos seguidos.
- [ ] No hay `<script>` en línea en ninguna plantilla (`grep -rn "<script>" app/templates` vacío).
- [ ] A 390 px y 1024 px no hay desplazamiento horizontal en Hoy, Avisos ni Informes.
- [ ] axe sin violaciones serias ni críticas en todas las vistas, claro y oscuro, escritorio y móvil.
- [ ] Todos los gráficos tienen `aria-label` con resumen y tabla equivalente; el 3D tiene lista equivalente.
- [ ] Un aviso nuevo de Evacuar suena y vibra en cualquier pantalla si la persona lo activó.
- [ ] Prueba con usuarios y SUS documentados en `documentacion/`.

# Plan 05: tablero con filtros, gráficos y mina 3D

> **Para Cursor.** Crea la pantalla **Tablero** (`/tablero`), mejora todos los gráficos ECharts (`app/static/js/charts.js`) y rehace la presentación de la mina 3D (`app/static/js/mine3d.js`). Usa los tokens del plan 02 y los estados de carga del plan 03.

## Parte A. Tablero con filtros (`/tablero`)

**Objetivo (pedido de Alejo):** ver la información por fechas o, si no se elige nada, cargar **los últimos datos disponibles**.

### A1. Ruta y permisos

- `GET /tablero` en `app/modules/dashboard/ui_router.py`, permiso `status.view` (todos los roles menos los externos).
- Entra en la cinta, en el grupo "El turno", con la clave `tablero`, el icono `graph-up` y el texto `copy.NAV["tablero"] = "Tablero"`.
- `/historial` redirige con 301 a `/tablero?vista=historial`, conservando los parámetros.

### A2. Barra de filtros (pegajosa bajo la cabecera)

| Filtro | Control | Por defecto |
|--------|---------|-------------|
| Periodo | Botones "Últimos datos" · "24 h" · "7 días" · "30 días" · "Personalizado" (abre dos `input type="date"` + horas) | **Últimos datos**: las 24 h que terminan en la última lectura (`data_bounds`) |
| Zona | `select` múltiple con búsqueda (Bootstrap + JS propio, sin librerías nuevas) | Todas |
| Gas | Chips conmutables (CO, H₂S, NO₂, CH₄, O₂, …) | Todos |
| Equipo | `select` dependiente de la zona | Todos |
| Nivel | Chips Normal · Vigilar · Actuar ya · Evacuar | Todos |
| Agrupar | Hora · Día · Semana (se ajusta solo según el periodo) | Automático |

Reglas de la barra:

- **Los filtros viven en la URL** (`?desde=2023-03-01&hasta=2023-03-31&zona=1,2&gas=CO,H2S&nivel=actuar`). Así se puede compartir, guardar en favoritos y volver con "Atrás".
- **Filtros activos como chips quitables** debajo de la barra, más "Limpiar filtros".
- Si el periodo pedido no tiene datos: estado vacío "No hay lecturas entre esas fechas. Los datos llegan hasta el 31/03/2023." con el botón "Ver últimos datos".
- En móvil, la barra se convierte en "Filtros (3)", que abre un offcanvas inferior con "Aplicar" (verde) y "Limpiar".
- **Al cambiar filtros**, solo se recargan las regiones (htmx, `hx-push-url="true"`, `hx-include="#filtros"`), con el estado de carga del plan 03 B4.

### A3. Contenido del tablero

```
[Filtros ……………………………………………………………………………………………… Descargar ▾]
┌ KPI ─────────┬──────────────┬──────────────┬──────────────┐
│ Lecturas     │ Avisos       │ % tiempo     │ Pico máximo  │
│ 12 480       │ 7 (2 Actuar) │ en Normal 96%│ CO 41 ppm    │
└──────────────┴──────────────┴──────────────┴──────────────┘
┌ Evolución por gas (líneas, con banda del límite) ─────────── 8 col ┐┌ Avisos por nivel ── 4 col ┐
│ zoom con deslizador abajo; leyenda clicable                        ││ barras apiladas por día   │
└────────────────────────────────────────────────────────────────────┘└───────────────────────────┘
┌ Mapa de calor zona × hora (máximo relativo al límite) ── 8 col ┐┌ Ranking de equipos ─ 4 col ┐
└─────────────────────────────────────────────────────────────────┘└───────────────────────────┘
┌ Tabla de lecturas (paginada, 25 filas, ordenable) ───────────────────────────────────────────┐
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Pestaña "Historial"** (`?vista=historial`): misma barra, con la tabla de lecturas y el gráfico de evolución ampliado. Reemplaza la pantalla vieja.
- **"Descargar ▾"**: "Datos filtrados (Excel)" e "Informe del periodo (PDF)". Ambos con `PG.download` y los mismos filtros.

### A4. Endpoints de datos

Crea `app/modules/dashboard/tablero_service.py` y `api_router.py`:

| Endpoint | Devuelve |
|----------|----------|
| `GET /api/tablero/kpis?…filtros` | `{lecturas, avisos, avisos_por_nivel, pct_normal, pico: {gas, valor, unidad, hora}}` |
| `GET /api/tablero/serie?…` | `{gases: [{codigo, unidad, limite: {vigilar, actuar, evacuar}, puntos: [[iso, valor]…]}], agrupado: "hora"}` |
| `GET /api/tablero/avisos-por-dia?…` | `{dias: [...], series: {vigilar:[...], actuar:[...], evacuar:[...]}}` |
| `GET /api/tablero/calor?…` | `{zonas:[...], horas:[...], valores:[[x,y,ratio]...]}` (`ratio` = máximo / límite de Vigilar) |
| `GET /api/tablero/ranking?…` | Los 10 equipos con más tiempo sobre el límite |
| `GET /api/tablero/lecturas?…&pagina=1` | Página de la tabla |
| `GET /api/tablero/exportar.xlsx?…` | Excel de los datos filtrados (plan 06) |

Detalles:

- Los filtros se parsean con un `FiltroTablero` (Pydantic) que usa `OptionalInt` y la normalización de vacíos del plan 01 (B6).
- Todo respeta `visible_sensor_ids(db, user)`.
- **Rendimiento:** usa `reading_grid` y agrega en SQL con `date_trunc` y `GROUP BY`, nunca en Python fila por fila. Si el periodo supera 7 días, devuelve como máximo unos 1.500 puntos por serie (agrupa por hora o por día). Agrega índices si `EXPLAIN` lo pide (con migración).

### A5. Prueba: `tests/integration/test_tablero.py`

- Sin parámetros, `/api/tablero/kpis` usa el rango que termina en la última lectura (no en `now()`).
- Con `desde`/`hasta` fuera del rango de datos, la respuesta viene vacía y la página muestra el estado vacío.
- `zona=` vacía no da 422.
- Un usuario con alcance de una sola zona no ve datos de otras zonas.
- Una serie de 30 días no pasa de 1.500 puntos.

## Parte B. Gráficos (ECharts 5.6, `charts.js`)

### B1. Tema único

Registra `echarts.registerTheme("vigia", {...})`, leyendo los tokens CSS al iniciar:

- **Tipografía:** Plex Sans de 12 px en ejes y 13 px en tooltip. Títulos de gráfico fuera del canvas, en HTML con Lora h3.
- **Colores de series** (sin colores de estado):

  | Serie | Color |
  |-------|-------|
  | 1 | `--c-agua` `#0E5A6B` |
  | 2 | `#5B7F3A` (líquen verde) |
  | 3 | `#7A5C99` (violeta brezo) |
  | 4 | `#9A6B2F` (ocre tierra) |
  | 5 | `#3E6F8E` (azul pizarra) |
  | 6 | `#6B7A73` (gris roca) |

  Agrega estos valores a `tokens.css` como `--data-1` a `--data-6` y verifica un contraste ≥ 3:1 contra blanco.
- **Los colores de estado solo se usan** para las bandas de límite y las barras "por nivel".
- **Rejilla:**
  - líneas horizontales de 1 px en `--border`, sin líneas verticales;
  - ejes sin línea, solo etiquetas en `--text-2`;
  - `grid: { left: 48, right: 16, top: 24, bottom: 40, containLabel: true }`.
- **Barras:** `borderRadius: [2, 2, 0, 0]`, `barMaxWidth: 28`.
- **Tooltip:** fondo blanco, borde de 1 px, radio de 4 px y sombra `--shadow-2`. Muestra valor con unidad, la hora en formato local y el estado frente al límite ("Normal · 12 ppm de 25").
- **Animación:** solo en la primera carga (400 ms); `animation: false` en las actualizaciones por sondeo y con `prefers-reduced-motion`.

### B2. Reglas de contenido

1. **Conteos con enteros:** `minInterval: 1` en todo eje de conteos (corrige el "0,5 avisos").
2. **Límites como bandas:** se dibujan con `markArea`, en franjas suaves de Vigilar, Actuar y Evacuar, más `markLine` discontinua con etiqueta "Límite 25 ppm".
3. **Huecos visibles:** `connectNulls: false`; un hueco de datos se ve como un corte, nunca como 0 (B12).
4. **"Ahora":** en gráficos con pronóstico, una línea vertical "Ahora". El pronóstico va en trazo discontinuo y con su banda de incertidumbre (cuantiles de `forecast_quantiles`) en `--data-1` al 15 %.
5. **Zoom:** `dataZoom` de tipo `inside` (rueda o pellizco) y un deslizador abajo en series de más de 24 h.
6. **Un solo dato:** si hay una sola categoría, se muestra una tarjeta-cifra en lugar del gráfico (evita la barra solitaria de "Avisos por zona").
7. **Accesibilidad:**
   - `aria: { enabled: true, decal: { show: false } }`;
   - cada gráfico tiene debajo `<details><summary>Ver datos en tabla</summary>…</details>` con la misma información.
8. **Leyenda** arriba a la izquierda, clicable para ocultar series y con la unidad entre paréntesis.
9. **Exportar imagen:** menú "⋯" con "Descargar imagen (PNG)" (`chart.getDataURL({ pixelRatio: 2, backgroundColor: "#fff" })`).

### B3. Gráficos nuevos o rehechos

| Dónde | Gráfico |
|-------|---------|
| Tablero | Evolución por gas (líneas con bandas), avisos por día (barras apiladas por nivel), mapa de calor zona × hora, ranking de equipos (barras horizontales) |
| Detalle de aviso | Últimas lecturas + pronóstico + límite + "Ahora" |
| Ficha de equipo (M3) | Mini gráfico (sparkline) de 24 h del gas peor, sin ejes, con el punto final marcado |
| Detalle de equipo | Pequeños múltiplos, un gráfico por gas en una rejilla de 2 columnas, con ejes X sincronizados (`echarts.connect`) |
| Resumen | Avisos por día apilados, zonas con más avisos y tiempo hasta cerrar por semana |
| Confiabilidad | Barras de recall, precisión y F1 con la marca de la meta de la tesis (`markLine` en 0,95, 0,90 y 0,92); histograma de minutos de anticipación con la zona 5–10 min sombreada |
| Laboratorio | Comparación de modelos (barras agrupadas), curva de calibración y curva precisión-recall |

### B4. Prueba

En `tests/e2e/test_tablero.py`, abre `/tablero` y exige:

- que cada `[data-chart]` tenga un `canvas` o el estado vacío, nunca un gráfico sin series;
- ninguna etiqueta del eje Y con decimales en gráficos de conteo (lee la opción con `echarts.getInstanceByDom(el).getOption()`);
- `minInterval == 1` donde `data-kind="conteo"`.

## Parte C. Mina 3D

**Problema actual:** el panel es oscuro y está casi vacío. Las zonas no tienen nombre (sale "nan"), y al pulsar no lleva a nada útil.

### C1. Escena

- **Fondo claro** (`--surface`) en el tema claro y `#0E1214` en sala/oscuro.
- **Corte de mina estilizado:**
  - el terreno arriba, con **curvas de nivel** dibujadas como líneas sobre la superficie (reutiliza la forma de `curvas-nivel.svg`, o genera `THREE.Line` concéntricas);
  - bajo el terreno, los niveles (superficie, manto 1, manto 2) como bloques de 4 px de grosor visual, con galerías como tubos.
- **Paleta:** roca en grises verdosos (`--c-liquen` al 20 %, 35 % y 50 % según la profundidad); galerías en `--c-musgo`.
- **Zonas como volúmenes translúcidos** sobre las galerías, coloreados por estado:
  - Normal muy suave (casi invisible, para que "lo normal" no grite);
  - Vigilar, Actuar y Evacuar cada vez más opacos;
  - Evacuar con un pulso lento de 1,5 s (estático con `reduced-motion`).
- **Equipos como pines** con forma según el estado, para no depender solo del color:
  - círculo = Normal;
  - triángulo = Vigilar o Actuar;
  - rombo = Evacuar;
  - anillo discontinuo = Sin datos.

### C2. Etiquetas e interacción

- **Etiquetas HTML** (capa `.mine3d__labels`) por zona: nombre (Plex 600, 13 px), chip de estado y el gas peor ("CO 38/25 ppm"). Tienen fondo blanco, borde de 1 px y 4 px de radio. Se ocultan si se solapan (detección simple por rectángulos).
- **Al pasar el ratón por un pin:** un tooltip con el equipo, el gas y su valor.
- **Al pulsar:**
  - un pin abre **M3** (ficha del equipo);
  - una zona centra la cámara en ella (animación de 600 ms) y filtra la lista de avisos de Hoy a esa zona.
- **Controles** visibles (botones de 40 px con icono y `aria-label`), arriba a la derecha:
  - "Girar" (activa/desactiva la rotación automática, apagada por defecto);
  - "Acercar" y "Alejar";
  - "Vista inicial";
  - "Vista 2D".
- **Teclado:**
  - Tab recorre las zonas en una lista oculta visualmente pero accesible;
  - Enter abre la zona;
  - las flechas giran la cámara.

### C3. Vista 2D (alternativa obligatoria)

- Un esquema SVG de los mismos niveles y zonas, con rectángulos de 4 px de radio y pines. Se genera desde los mismos datos de `/dashboard/api/mina3d`.
- Se muestra cuando:
  - no hay WebGL;
  - `prefers-reduced-motion`;
  - el usuario elige "Vista 2D" (preferencia guardada);
  - el dispositivo tiene menos de 4 GB de memoria (`navigator.deviceMemory`).
- Es también la vista de la sala si la tarjeta gráfica es débil.

### C4. Datos

- **`mine3d_snapshot` debe devolver:**
  - por zona: `nombre` limpio (B9), `estado`, `peor: {gas, valor, limite, unidad}` y `equipos: [{id, nombre, estado, x, y, z}]`;
  - además, `datos_hasta`.
- Si los equipos no tienen coordenadas, distribúyelos de forma determinista a lo largo de la galería de su zona (con un *hash* del id) para que no salten entre recargas.
- Actualización por sondeo cada 15 s: solo se cambian colores y etiquetas, sin reconstruir la escena.

### C5. Rendimiento

- `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`.
- Pausa el render cuando el panel no está visible (`IntersectionObserver` y `document.hidden`).
- Geometrías compartidas e instanciadas (`InstancedMesh`) para los pines.
- Objetivo: ≥ 50 fps en un portátil integrado y < 30 MB de memoria de GPU.

### C6. Prueba

En `tests/e2e/test_tablero.py::test_mina3d`:

- Hoy carga el canvas o la vista 2D.
- Hay tantas etiquetas como zonas.
- Ninguna etiqueta dice "nan".
- Pulsar el primer pin abre M3.
- Con `page.emulate_media(reduced_motion="reduce")` se muestra la vista 2D.

## Criterios de aceptación

- [ ] `/tablero` sin parámetros muestra las últimas 24 h con datos.
- [ ] Cambiar cualquier filtro actualiza la URL y las regiones sin recargar la página.
- [ ] Ningún gráfico muestra decimales en conteos, ceros falsos ni una barra solitaria.
- [ ] Cada gráfico tiene una alternativa en tabla.
- [ ] La mina 3D muestra nombres, estados y lleva a la ficha del equipo; la vista 2D funciona.

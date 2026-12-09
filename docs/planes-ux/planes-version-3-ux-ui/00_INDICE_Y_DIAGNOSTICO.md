# Planes v3 de UX/UI de Vigía: índice y diagnóstico

> **Para Cursor (modo agente).** Esta carpeta reemplaza a `docs/planes-ux/` (v2). Ejecuta los planes en el orden de la tabla. Cada plan tiene pasos numerados, archivos exactos, código de referencia y criterios de aceptación. Al terminar cada plan, corre las pruebas que ese plan indica y marca la casilla en la sección "Avance" de este archivo.
>
> El nombre de la carpeta es `docs/planes-version-3-ux-ui/` (sin espacios ni tildes) para que Cursor la encuentre bien con `@`.

## Reglas que no cambian (valen para todos los planes)

1. Todo el texto visible sale de `app/shared/copy.py`. Nada de cadenas sueltas en plantillas ni en JS (en JS se usa `PG.t("clave")`, que lee `window.VIGIA_COPY`).
2. Todos los colores salen de `app/static/css/tokens.css`. Ningún `#hex` fuera de ese archivo, salvo `app/shared/design_tokens.py` (PDF/Excel), que se genera a partir de los mismos valores.
3. Nada desde CDN. Todo vive en `app/static/vendor/` o `app/static/fonts/`.
4. CSP `script-src 'self'`: sin scripts en línea, sin `onclick=`, sin `hx-on`, **sin `hx-vals='js:…'`** (requiere `eval` y la CSP lo bloquea; ver B5).
5. Nunca `Base.metadata.create_all`. Cualquier cambio de datos va con migración Alembic.
6. No tocar ni leer `.env`. Si hace falta una variable nueva, se documenta en `.env.example`.
7. Los colores de alerta (Normal, Vigilar, Actuar ya, Evacuar, Sin datos) **nunca** se reutilizan para decorar. Siempre van con icono + palabra.
8. **Radio máximo de 4 px** en todo (tarjetas, botones, campos, modales, chips, tablas, imágenes, gráficos, 3D overlay, PDF). Solo los puntos y avatares circulares pueden ser `50%`.
9. Ningún estilo en línea (`style="…"`) en plantillas. Si se necesita un valor dinámico, se usa una clase o una variable CSS fijada por JS.

## Orden de ejecución

| # | Archivo | Qué resuelve | Pruebas del plan |
|---|---------|--------------|------------------|
| 01 | `01_CORRECCIONES_URGENTES.md` | Los 14 fallos encontrados en el recorrido en vivo (botones que no hacen nada, 500, 404, 422, "nan", minutos crudos) | `test_barrido_rutas.py`, `test_botones.py`, `test_ayuda_slugs.py` |
| 02 | `02_SISTEMA_VISUAL.md` | Verde sostenible, Lora + IBM Plex, bordes de 4 px, rejilla y espaciado | `test_tokens_guard.py` |
| 03 | `03_COMPONENTES_CARGANDO_Y_MODALES.md` | Botones, tarjetas, tablas, **estados de carga** (pantalla, botón, descarga) y **modales estratégicos** | `test_cargando.py`, `test_modales.py` |
| 04 | `04_PANTALLAS.md` | Cada vista interna y externa, una por una, menos amontonada y alineada | `test_vistas_diseno.py` |
| 05 | `05_TABLERO_GRAFICOS_Y_3D.md` | Tablero con filtros por fecha (por defecto, los últimos datos), gráficos ECharts, mina 3D | `test_tablero.py` |
| 06 | `06_INFORMES_PDF_Y_EXCEL.md` | PDF y Excel nuevos (portada, "De un vistazo", gráficos nativos en Excel) | `test_informes_archivos.py` |
| 07 | `07_ASISTENTE.md` | El asistente (LLM) vuelve al menú, siempre visible, con mejor conversación | `test_asistente_ui.py` |
| 08 | `08_RESPONSIVE_PRUEBAS_Y_CIERRE.md` | Responsive sin desbordes, accesibilidad, pendientes de v2, limpieza y criterios finales | `test_desborde.py`, `test_a11y.py`, suite completa |

## Recursos incluidos en esta carpeta

- `fuentes-lora/woff2/`: Lora 400, 500, 600, 700 e itálica 400 (subconjunto latin, fontsource 5.3.1), para la web. Van en `app/static/fonts/lora/`.
- `fuentes-lora/ttf/`: Lora Regular, SemiBold, Bold e Italic, para ReportLab. Van en `app/static/fonts/ttf/`.
- `fuentes-lora/OFL-Lora.txt`: licencia SIL OFL 1.1.
- `recursos/curvas-nivel.svg`: dibujo de curvas de nivel (usa `currentColor`). Va en `app/static/img/`.

## Diagnóstico (9 dic 2026)

Se levantó Vigía con PostgreSQL y los datos de `data/processed/Procesamiento_de_Datos.csv`. Se crearon usuarios de los 6 roles (admin, supervisor_seguridad, operador, gerencia, analista, auditor) y 4 avisos de prueba (Vigilar, Actuar ya, Evacuar, Alerta). Un robot (Playwright + Chrome) hizo tres cosas:

- Recorrió cada enlace visible por rol.
- Pulsó cada botón no destructivo, anotando si navegaba, pedía datos al servidor o cambiaba la pantalla.
- Midió desbordes a 390, 768 y 1440 px.

### Lo que funciona (v2 quedó bien en esto)

- Tema Páramo con Bootstrap 5.3.9.
- Iconos vía `icons.py`.
- Cinta lateral por grupos.
- Mina 3D carga sin errores de consola.
- F1–F9 de v2 corregidos.
- Laboratorio en pestañas.
- Pantalla de turno.
- PDF con IBM Plex.

### Fallos encontrados (detalle y solución en el plan 01)

| Id | Dónde | Qué pasa | Roles |
|----|-------|----------|-------|
| B1 | `/laboratorio/resultados` | **Error 500**: `copy.EMPTY.tabla` (EMPTY es un dict) en `app/modules/dashboard/ui_router.py:1085` | admin, analista |
| B2 | Enlace "¿Cómo se usa?" de cada pantalla | **404**: apunta a `/ayuda/zonas`, `/ayuda/historial`, `/ayuda/calidad`, `/ayuda/cargar`, `/ayuda/contactos`, `/ayuda/equipo`, que no existen | todos |
| B3 | `/ayuda/avisos`, `/ayuda/informes`, `/ayuda/limites`, `/ayuda/confiabilidad` | **404** para roles cuyo manual no incluye esa página, pero el enlace se les muestra igual | operador, gerencia, supervisor |
| B4 | `/ajustes/limites` | **403**: el enlace aparece para analista aunque no tiene permiso | analista |
| B5 | `/informes` | La vista previa nunca carga: `hx-vals='js:…'` viola la CSP (`unsafe-eval`). Por eso **"Descargar PDF" queda deshabilitado para siempre** y los botones "7 días / 30 días / Este mes" no producen ningún cambio visible | admin, gerencia, supervisor, analista |
| B6 | `/avisos` botón "Filtrar" | **422** cuando la zona es "Todas" (`site_id=` vacío no se convierte a `int`) | todos |
| B7 | `/historial` botón "Ver" | **422** por la misma causa (`site_id=`) | todos |
| B8 | `/mi-cuenta` botón "Actualizar" | No da ninguna señal (ni carga, ni aviso de guardado) | todos |
| B9 | Zonas en toda la app | La zona se llama **"nan"**: el ETL guardó `str(NaN)` en `sites.name`. Aparece en títulos de aviso, tabla de Hoy, 3D, Resumen, PDF y Excel | todos |
| B10 | Frescura de datos | **"No llegan datos desde hace 523089 min"** y el mismo texto repetido tres veces (barra superior, franja y tarjeta de estado) | todos |
| B11 | Tarjetas de aviso | "Ahora", "En 10 min" y "Límite" salen como "—" aunque el sensor sí tiene lecturas y límites | todos |
| B12 | Detalle de aviso | Gráfico "En los próximos 12 minutos" plano en 0 (el ciclo de pronóstico rellena con 0.0) | todos |
| B13 | `/resumen` | Las 4 cifras se aprietan en columnas de 45 px (el texto se parte palabra por palabra); "Zonas con más avisos" y "Avisos por día" son texto plano sin gráfico | gerencia, admin, supervisor |
| B14 | CSS | Token inexistente `var(--r-control)` (el real es `--r-ctrl`) | n/a |

### Problemas de diseño (se resuelven en los planes 02–07)

- **No se siente "ambiental".** El acento es azul petróleo (`#0E5A6B`), no verde. Los botones principales no evocan sostenibilidad.
- **Bordes redondeados grandes**: 6, 10, 14, 16, 18 y 999 px. Alejo pide máximo 4 px.
- **Hoy está amontonada**:
  - 4.100 px de alto en escritorio y 7.450 px en móvil.
  - La tabla de sensores tiene más de 60 filas con el mismo texto de relleno ("Por ahora mostramos solo lo que marcan los sensores").
  - No hay agrupación por zona ni por gas.
- **Mina 3D**: oscura, casi vacía, sin etiquetas útiles ni interacción que lleve a algún lado.
- **Gráficos pobres**: Resumen sin gráficos, ejes con decimales para conteos, gráficos de una sola barra.
- **PDF**:
  - Título duplicado.
  - Seriales en vez de nombres.
  - Sección "Lecturas por gas" vacía.
  - Ejes con 0,5 avisos.
  - Falta la página "De un vistazo" en el resumen.
- **Excel**: sin gráficos nativos, sin filtros, sin formato de número ni ancho de columnas.
- **No hay un tablero con filtros por fecha.** Historial solo filtra por zona y "últimas N horas".
- **Asistente invisible.** Solo aparece como un icono pequeño en la barra superior, y únicamente si `ASSISTANT_PROVIDER` no es `off`, que es el valor por defecto de `app/core/config.py:49`. No hay entrada "Preguntar" en la cinta (la clave no existe en `navigation._ITEMS` ni en `copy.NAV`). Detalle en el plan 07.
- **Estados de carga incompletos.**
  - Existen `.skeleton` y `PG.busy`, pero solo en 10 lugares.
  - Las descargas de PDF y Excel no muestran progreso.
  - Cambiar de pantalla no da señal.

### Pendientes de v2 que siguen abiertos (se cierran en el plan 08)

1. `tests/test_barrido_rutas.py` no existe.
2. `tests/test_a11y.py` sigue siendo la versión vieja.
3. Sonido y vibración de avisos críticos (opcional, con permiso del usuario).
4. Página "De un vistazo" en el PDF de resumen (`copy.GLANCE` existe y no se usa).
5. Limpieza:
   - Ilustraciones viejas en 403/404/500.
   - `login-hero.svg` en invitar/recuperar.
   - `sprite.svg` (Lucide).
   - TTF de Atkinson.
   - `base.css`.
6. Imágenes en WebP, unos 17 `style="` en pantallas secundarias, cadenas sueltas ("Descargar informe", "sensores") y dependencias de Python sin actualizar.

## Decisión de tipografía (explicación para Alejo)

Lora es una serif muy bonita para **títulos y textos de lectura**. En números pequeños y tablas (ppm, %, horas), sus remates y sus cifras de estilo antiguo hacen que un 3 se confunda con un 8 a 13 px, y las columnas no se alinean. En una herramienta de seguridad eso es un riesgo. Por eso:

- **Lora** (400, 500, 600, 700 e itálica): títulos de página, títulos de tarjeta, cifras grandes de portada, textos de ayuda largos y portada y títulos del PDF.
- **IBM Plex Sans** (ya instalada): botones, menú, formularios, tablas, etiquetas y toda cifra de medición, con `font-variant-numeric: tabular-nums`.
- **IBM Plex Mono**: solo para seriales de equipos y códigos.

Así la plataforma gana el carácter cálido y "natural" de Lora sin perder legibilidad en los datos.

## Avance

- [x] 01 Correcciones urgentes
- [x] 02 Sistema visual
- [x] 03 Componentes, carga y modales
- [x] 04 Pantallas
- [x] 05 Tablero, gráficos y 3D
- [x] 06 Informes PDF y Excel
- [x] 07 Asistente
- [x] 08 Responsive, pruebas y cierre

## Indicación inicial para Cursor

> Lee `@docs/planes-version-3-ux-ui/00_INDICE_Y_DIAGNOSTICO.md` y ejecuta el plan 01 completo. No pases al siguiente plan hasta que `pytest tests/test_barrido_rutas.py tests/test_botones.py tests/test_ayuda_slugs.py` pase. Respeta las 9 reglas del índice.

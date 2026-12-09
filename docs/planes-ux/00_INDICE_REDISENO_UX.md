# Rediseño UX/UI de Vigía (Plan 27): índice, decisión técnica y cómo usar estos planes con Cursor

Versión 2, 9 de diciembre de 2026. Reemplaza la versión 1 de esta carpeta. Estos planes no cambian código por sí mismos: están escritos para pegarlos en Cursor uno por uno.

## Qué cambió frente a la versión 1

- **Base visual con Bootstrap 5.3.9** servido localmente, con un tema propio de Vigía. Hoy la interfaz es solo CSS propio, por eso se ve como una plantilla plana, sin componentes pulidos.
- **Botones, íconos y componentes** se rediseñan sobre Bootstrap (plan 04) con Bootstrap Icons.
- **Profundidad, movimiento y 3D** (plan 05): CSS 3D en tarjetas y franja de estado, y un corte 3D de la mina con Three.js en Hoy e Ingresar.
- **Paleta nueva «Páramo»** (plan 02), inspirada en los páramos de Cundinamarca y en el desarrollo sostenible: fondo verde niebla `#F3F6F4`, texto verde bosque `#132420`, acento agua de páramo `#0E5A6B`. Los colores de alerta de gas se separan del verde de marca para que nunca se confundan.
- **Tipografía IBM Plex** (Sans, Sans Condensed para cifras y títulos, Mono para el Laboratorio), en lugar de Atkinson y Barlow.
- **Barrido de fallos** (plan 08, Parte A): 9 fallos de botones y rutas, con arreglo y pruebas automáticas por rol. Se hace **primero**.
- **Librerías y fuentes ya instaladas** en `app/static/vendor/` y `app/static/fonts/` (ver `VERSIONS.md`).
- Los 9 planes se reorganizaron para que cada uno sea una tarea completa para Cursor.

## Libertad de diseño y propósito

- **No hay que copiar los mockups** de `mockups/` ni del Plan 22. Estos planes son la referencia; donde un mockup contradiga un plan, manda el plan.
- Vigía es una **herramienta de apoyo para la seguridad minera**: ayuda a ver y anticipar, pero no reemplaza el detector personal ni los procedimientos de la mina. Esta frase vive en `copy.SUPPORT_NOTE` y aparece en Ingresar, Ayuda y el pie de los informes.
- Todo el diseño se ordena en una prioridad: **primero que la alerta se entienda, después que se vea bien.**

## Decisión técnica

| Opción | ¿Funciona con FastAPI + Jinja2 + htmx? | Decisión |
|---|---|---|
| **Bootstrap 5.3.9** (CSS + JS, sin jQuery) | Sí, directamente en las plantillas | **Elegida** |
| Material UI (MUI) | No. Es una librería de React: obliga a reescribir todo el frontend como SPA y dejar FastAPI solo como API | Descartada |
| Material Web (`@material/web`) | Sí, son componentes web | Descartada: Google la dejó en mantenimiento en 2024 |
| Solo CSS propio | Sí | Es lo de hoy; se queda como capa de tema sobre Bootstrap |

Bootstrap 5.3 permite tematizar con variables CSS (`--bs-*`) **sin compilar Sass**, así que no hace falta Node en el proyecto. Los tokens de Vigía siguen siendo la fuente única de verdad y se mapean a Bootstrap (plan 02).

## Problemas que resuelve (resumen del diagnóstico)

| Problema | Dónde | Plan |
|---|---|---|
| Interfaz plana, sin componentes ni profundidad | `app/static/css/*`, solo CSS propio | 01, 04, 05 |
| Botones con tres sistemas de clases (`btn-ghost`, `btn--quiet`, `btn--ghost` inexistente) | plantillas, `charts.js` | 04 |
| Íconos repetidos en el menú; el botón de menú usa el ícono de ajustes | `base.html` | 03 |
| «Equipos» (zonas) y «Equipo» (personas) en el mismo menú; «Ayuda» solo para administradores | `copy.py`, `base.html` | 06 |
| Errores genéricos («Error de solicitud», «Sin filas») y vacíos sin salida | `app.js`, macros | 06 |
| Hoy muy lejos del mockup del Plan 22; tarjetas dentro de tarjetas | `_hoy_inner.html`, `zone_card` | 07 |
| Informes con Helvetica, barras genéricas; Excel con la marca vieja «Plataforma Gases» | `modules/reports/*` | 07 |
| Vigilar y Actuar ya casi iguales con daltonismo (ΔE 5,1 → 10,8 con la paleta nueva) | `tokens.css` | 02 |
| Botones que no responden o dan error; enlaces a rutas que no existen (`/equipos/{id}`) | `app.js`, `pages/*.js`, `sites/list.html` | 08 (Parte A) |
| Sin aviso de datos viejos, sin sonido global (análisis previo) | `base.html`, `sala.js` | 06, 08 |

## Orden de ejecución

| Paso | Archivo | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 0 | `08_RESPONSIVE_ACCESIBILIDAD_Y_QA.md`, **solo la Parte A** | Arreglar F1 a F5 y crear las pruebas del barrido | Medio |
| 1 | `01_BASE_TECNICA_E_INSTALACION.md` | Verificar Bootstrap, Bootstrap Icons y Three.js (ya copiados); cargarlos; actualizar dependencias de Python; ajustar la prueba que hoy prohíbe Bootstrap | Bajo |
| 2 | `02_PALETA_TOKENS_Y_TEMA_BOOTSTRAP.md` | Paleta «Páramo» con contraste AA y tema de Bootstrap | Medio |
| 3 | `03_TIPOGRAFIA_ICONOS_E_IMAGENES.md` | IBM Plex, íconos únicos, mosaicos de ícono en lugar de ilustraciones, foto real en Ingresar | Medio |
| 4 | `04_COMPONENTES_BOTONES_Y_FORMULARIOS.md` | Botones, insignias, tarjetas, formularios, tablas, modales, toasts | Medio |
| 5 | `05_MOVIMIENTO_PROFUNDIDAD_Y_3D.md` | Elevación, microinteracciones, CSS 3D y corte 3D de la mina | Alto |
| 6 | `06_NAVEGACION_LENGUAJE_Y_ERRORES.md` | Menú por tareas, primer ingreso, lenguaje operativo, errores y vacíos | Medio |
| 7 | `07_PANTALLAS_E_INFORMES.md` | Las 26 vistas, una por una, más Informes, PDF y Excel | Alto |
| 8 | `08_RESPONSIVE_ACCESIBILIDAD_Y_QA.md`, Partes B a E | Móvil, tableta, WCAG 2.1 AA, barrido por rol y verificación final | Medio |

## Cómo pasarle cada plan a Cursor

1. Adjunta el plan con `@docs/planes-ux/0X_....md` y las reglas `@.cursor/rules/vigia-ui.mdc`, `@.cursor/rules/vigia-lenguaje.mdc`, `@.cursor/rules/vigia-graficos.mdc`.
2. Pega este mensaje (para el paso 0, adjunta el plan 08 y escribe «solo la Parte A»):

```text
Implementa el plan adjunto paso a paso. Respeta CLAUDE.md: textos solo desde app/shared/copy.py,
colores solo con tokens de tokens.css (mapeados a --bs-* en vigia-bootstrap.css), todo servido
localmente, sin CDN. Usa componentes de Bootstrap 5.3 con las clases del tema Vigía del plan 04.
Al terminar cada paso corre `python scripts/verify.py --fast` y muéstrame qué criterios de
aceptación cumpliste. No cambies lógica de negocio ni modelos de datos salvo que el plan lo diga.
Commits con el formato feat(ui): 27.<plan>.<paso> descripción.
```

3. Revisa la app en `http://localhost:8000` a 1440 px, 1024 px y 390 px de ancho antes de seguir con el siguiente plan.
4. Actualiza `CLAUDE.md` (sección Frontend) cuando termines el plan 01: «Bootstrap 5.3 local con tema Vigía; Bootstrap Icons; Three.js solo en el corte de la mina.»

## Reglas para todos los planes

- **Los colores de estado son solo para estados de gas** (Normal, Vigilar, Actuar ya, Evacuar, Sin datos). Nunca para decorar ni para los `btn-success`/`btn-danger` genéricos de Bootstrap.
- **El estado nunca depende solo del color:** siempre ícono propio, palabra y, en gráficos, línea etiquetada.
- **El movimiento nunca compite con una alerta.** Con Actuar ya o Evacuar en pantalla, se pausan las animaciones decorativas (plan 05).
- **Cero textos en duro** en plantillas o JS; todo sale de `app/shared/copy.py`.
- **Cero colores, tamaños o radios en duro.** Solo variables de `tokens.css`.
- **Nada desde CDN.** Todo en `app/static/vendor/`.
- El Laboratorio puede seguir siendo técnico, pero visualmente aparte.

## Definición de terminado

- Un operario nuevo, sin explicación, responde en menos de 10 segundos en Hoy: «¿está todo bien?», «¿dónde hay problema?» y «¿qué tengo que hacer?».
- `python scripts/verify.py --fast` pasa.
- `tests/e2e/test_a11y.py` (axe) sin violaciones serias ni críticas en todas las vistas.
- `tests/e2e/test_barrido_rutas.py` pasa con los 5 roles: ningún botón ni enlace lleva a error.
- Lighthouse en Hoy: rendimiento ≥ 85 y accesibilidad ≥ 95 en escritorio.
- Ninguna plantilla tiene `style="`, y los CSS propios no tienen hex en duro.

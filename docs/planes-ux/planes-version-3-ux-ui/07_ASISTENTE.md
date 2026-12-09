# Plan 07: asistente (LLM) visible y con mejor conversación

> **Para Cursor.** El asistente ya existe y su servidor es completo:
>
> - `app/modules/assistant/` con proveedores Gemini y Ollama;
> - 13 herramientas (avisos, gases, límites, datos, gráficos, informes, manual…);
> - fuentes del manual, valoración y gráficos.
>
> El problema es la **interfaz**: casi nadie lo encuentra. Este plan lo hace visible siempre y mejora la conversación. No cambies la lógica de herramientas ni los prompts salvo lo indicado.

## Diagnóstico: por qué "no aparece"

1. **Está oculto por configuración.** `templating.py:23` define `assistant_on = provider != "off"`, y en `app/core/config.py:49` el valor por defecto es `"off"`. Si el `.env` no tiene `ASSISTANT_PROVIDER` (o tiene `off`), la plantilla no pinta ni el botón, ni el panel, ni `assistant.js`. Ningún mensaje dice por qué.
2. **Cuando está activo, solo es un icono de 40 px sin texto** en la barra superior (`base.html:75`). No hay entrada en la cinta lateral ni en la barra inferior móvil, y la clave `preguntar` no existe en `navigation._ITEMS` ni en `copy.NAV`.
3. **Con `gemini` y sin `GEMINI_API_KEY`**, el icono aparece pero toda pregunta responde "no disponible sin conexión", sin explicar qué falta.
4. **El panel es un `<aside hidden>` sencillo:**
   - no muestra las sugerencias hasta escribir;
   - no tiene indicador de "pensando";
   - no se puede ampliar;
   - no guarda la conversación al cambiar de pantalla;
   - en móvil tapa todo sin un botón claro para volver.

> **Nota para Alejo (no para Cursor):** revisa que tu `.env` tenga `ASSISTANT_PROVIDER=gemini` y `GEMINI_API_KEY=` con tu clave, o `ASSISTANT_PROVIDER=ollama` con Ollama corriendo. Con este plan, aunque falte la clave, el asistente aparecerá y dirá qué falta.

## Parte A. Siempre visible

1. **Entrada en la cinta**, grupo "El turno":

   ```python
   {"key": "preguntar", "href": "/preguntar", "group": "turno", "perm": "status.view"}
   ```

   Agrega `copy.NAV["preguntar"] = "Preguntar"` y `NAV_ICON["preguntar"] = "chat-square-text"`.
2. **Barra inferior móvil:** Hoy, Avisos, Zonas, **Preguntar** y Más.
3. **Barra superior:** botón con icono y texto "Preguntar" (solo icono por debajo de 768 px), con el atajo de teclado `Ctrl + K` / `⌘ + K`, que se anuncia en el `title`.
4. **Ya no depende de `assistant_on()`.** El botón y el panel **siempre** se pintan. Lo que cambia es el estado:

   | Estado (`assistant_status()`) | Qué ve el usuario |
   |-------------------------------|-------------------|
   | `listo` | Conversación normal |
   | `sin_clave` (gemini sin clave) | Tarjeta: "El asistente necesita una clave para responder. Pide a un administrador que la configure." Para admin, además: "Agrega `GEMINI_API_KEY` en el archivo `.env` y reinicia." Mientras tanto, el buscador del manual funciona |
   | `apagado` (`off`) | Igual, con "El asistente está apagado en esta instalación". El buscador del manual (`search()` de `manual_index`) sigue respondiendo con enlaces a la ayuda |
   | `sin_conexion` (Ollama o Gemini no responden) | "No pudimos conectar con el asistente. Intenta de nuevo en un momento." con "Reintentar" |

   Implementa `assistant_status()` en `app/modules/assistant/providers/__init__.py`. Expónlo como global de Jinja y en `GET /api/asistente/estado`. **No envíes nunca la clave ni partes de ella al navegador.**
5. **En Hoy, detalle de aviso, tablero y ayuda:** un botón secundario "Preguntar sobre esto" que abre el panel con una pregunta prellenada y el **contexto** de la pantalla (`{"pantalla": "aviso", "id": 12}` en el cuerpo de `/api/asistente`). El servidor ya puede usar ese contexto en el prompt de sistema; agrega el campo opcional `contexto` a `AskBody`.

## Parte B. Dos formas: panel lateral y página completa

1. **Panel lateral** (`assistant/panel.html`):
   - 420 px a la derecha en escritorio, encima del contenido y con sombra `--shadow-2`;
   - pantalla completa en móvil con el botón "← Volver" arriba;
   - radio de 4 px en el borde izquierdo;
   - abre con una animación de 200 ms (sin animación con `reduced-motion`).
   - Botones de la cabecera:
     - "Ampliar", que lleva a `/preguntar` con la conversación;
     - "Nueva conversación";
     - "Cerrar".
2. **Página `/preguntar`** (nueva, plantilla `assistant/page.html`):
   - conversación centrada a 760 px;
   - a la izquierda (escritorio), la lista de "Conversaciones recientes" del usuario, leída de `assistant_turns` y agrupada por sesión;
   - a la derecha, "Preguntas sugeridas" y "Qué puedo hacer".
3. **La conversación persiste** al cambiar de pantalla (`sessionStorage` con las últimas 20 entradas y el `turn_id` del servidor). Al volver a abrir el panel se muestra donde quedó.

## Parte C. Mejor conversación

1. **Bienvenida útil:** al abrir sin historial se muestran:
   - "Pregúntame por los gases, los avisos o cómo usar Vigía";
   - **4 sugerencias** como botones (de `/api/asistente/sugerencias`, que ya existe y depende del rol);
   - la línea "Los datos llegan hasta el 31/03/2023".
2. **Mensajes:**
   - usuario a la derecha con fondo `--c-bosque-50`;
   - asistente a la izquierda sobre blanco con borde de 1 px;
   - radio de 4 px;
   - ancho máximo del 85 %;
   - texto en Plex de 15 px (Lora no, porque es interfaz).
3. **Markdown seguro:** el asistente devuelve texto con listas y negritas. Renderízalo con un *parser* mínimo propio (listas, negrita, cursiva, enlaces internos que empiecen por `/`). **No uses `innerHTML` con texto del modelo**: construye nodos. Sin librerías externas.
4. **"Pensando…":** mientras espera, una burbuja con tres puntos animados y el texto accesible "Pensando…" (`aria-live="polite"`). Más el botón "Detener", que aborta el `fetch` con `AbortController`. Si tarda más de 20 s: "Está tardando más de lo normal…".
5. **Bloques ricos** (ya llegan del servidor como `blocks`):
   - `chart`: gráfico ECharts con el tema del plan 05, de 220 px de alto, con el botón "Ampliar" que abre un modal `xl`;
   - `table`: tabla con el componente de la app, con cifras a la derecha y "Ver todas" si pasa de 8 filas;
   - `report`: tarjeta con icono PDF o Excel, nombre y botón "Descargar" con `PG.download` (plan 03 B3);
   - `link`: botón secundario hacia la pantalla ("Abrir el aviso").
6. **Fuentes:** el `<details>` "De dónde sale esto" con enlaces a la ayuda (ya existe `addSources`) se muestra plegado y con un contador ("3 fuentes").
7. **Valoración:** 👍 / 👎 (botones con `aria-label` "Me sirvió" / "No me sirvió"). Con 👎 se abre un campo opcional "¿Qué faltó?". Ya existe `/api/asistente/{id}/valoracion`.
8. **Copiar respuesta** y **"Hacer otra pregunta sobre esto"** (rellena el campo con "Y …").
9. **Entrada:**
   - `textarea` que crece hasta 6 líneas;
   - `Enter` envía y `Shift+Enter` hace salto de línea;
   - contador cuando pasa de 1.800 de 2.000 caracteres;
   - botón "Enviar" verde con estado ocupado.
10. **Errores:**
    - 429: "Hiciste muchas preguntas seguidas. Espera un minuto.";
    - 401: lleva a ingresar;
    - otros: mensaje y botón "Reintentar" en la misma burbuja.
11. **Aviso fijo y discreto** bajo el campo: `copy.ASK_DISCLAIMER` ("Este asistente no reemplaza la comunicación de emergencia").

## Parte D. Seguridad y CSP

- Todo en `assistant.js` y `assistant-page.js`, sin scripts en línea.
- El CSRF se manda como ya se hace (`csrf()`).
- El texto del modelo se inserta con `textContent` o con nodos construidos (ver C3). Los enlaces solo se aceptan si empiezan por `/` o son las URL de descarga que da el servidor.
- `connect-src 'self'`: el navegador nunca habla con Gemini directamente; todo pasa por `/api/asistente`.

## Parte E. Pruebas: `tests/e2e/test_asistente_ui.py`

Usa un proveedor simulado: `ASSISTANT_PROVIDER=fake` solo en pruebas (agrega `FakeProvider` en `providers/fake.py`, con respuestas fijas que incluyan texto, tabla, gráfico e informe). Agrega `"fake"` al `Literal` de config, permitido solo si `ENV=test`.

Comprueba:

- "Preguntar" está en la cinta (escritorio) y en la barra inferior (390 px) para los 6 roles.
- `Ctrl+K` abre el panel y el foco va al campo.
- Al abrir aparecen 4 sugerencias. Pulsar una envía la pregunta y se ve "Pensando…" y luego la respuesta.
- La respuesta simulada pinta la tabla, el gráfico (canvas) y la tarjeta de informe. "Descargar" dispara una descarga.
- 👍 envía la valoración (200).
- Con `ASSISTANT_PROVIDER=off`, el botón sigue visible y el panel muestra el estado `apagado` con el buscador del manual funcionando.
- Al navegar a otra pantalla y reabrir, la conversación sigue ahí.
- A 390 px, el panel es de pantalla completa y nada se desborda.

## Criterios de aceptación

- [ ] El asistente se ve en el menú y en la barra superior en todas las pantallas, para todos los roles con `status.view`.
- [ ] Sin clave o apagado, el usuario entiende por qué y puede buscar en el manual.
- [ ] Las respuestas muestran tablas, gráficos, informes descargables, fuentes y valoración.
- [ ] Existe la página `/preguntar` con el historial.

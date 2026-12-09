# Plan 27.6: Navegación, primer ingreso, lenguaje operativo, errores y estados vacíos

> Instrucción para el agente de Cursor: este plan tiene dos partes. Ejecuta primero la parte A (navegación y primer ingreso) y luego la parte B (lenguaje, errores y vacíos). Parte del trabajo de la versión 1 ya existe en el código (`app/static/js/tour.js`, `copy.PAGE_PURPOSE`, `copy.TOUR`, `copy.client_strings()`): reutilízalo y adáptalo a componentes de Bootstrap en lugar de rehacerlo desde cero.

**Contexto:** Vigía es una herramienta de **apoyo** a la seguridad minera. Los textos deben recordarlo: orientan y avisan, pero la decisión es del supervisor de turno con la medición en sitio (ya existe `copy.ASK_SAFETY`, úsalo como referencia de tono).

# Parte A: Navegación y primer ingreso

## Objetivo

Que el usuario **siempre sepa dónde está, qué puede hacer ahí y cómo volver**, y que la primera vez que entra alguien le explique en un minuto cómo leer Vigía.

## Problemas actuales

- El menú dice «Equipos» para las zonas y «Equipo» para las personas (`copy.NAV`). Son casi la misma palabra para dos cosas distintas.
- «Ayuda» está dentro del grupo de Administración en `base.html`, así que operarios y gerencia no la ven.
- La barra superior no dice en qué pantalla estás; solo muestra el sitio y la hora de los datos.
- No hay migas de pan ni botón «Volver» en fichas (aviso, sensor, modelo).
- No hay ningún recorrido inicial; el usuario cae en Hoy sin saber qué significan los colores ni los botones.
- La navegación inferior en móvil tiene «Hoy» escrito en duro y usa el mismo ícono para «Más» que para el menú.

## Nuevo mapa de navegación

Agrupado por lo que la persona quiere hacer, no por módulo del sistema. Los grupos se muestran solo si el rol tiene al menos una entrada.

| Grupo | Entrada (texto nuevo) | Ruta | Quién la ve |
|---|---|---|---|
| **El turno** | Hoy | `/` | Todos |
| | Avisos (con contador de abiertos) | `/avisos` | `alerts.view` |
| | Zonas y sensores | `/zonas` | `status.view`, `predictions.view` |
| | Historial | `/historial` | `history.view` |
| **Informes** | Informes | `/informes` | `reports.export` |
| | Resumen para gerencia | `/resumen` | gerencia, admin |
| | Qué tan bien avisa Vigía | `/confiabilidad` | gerencia, analista, admin |
| **Datos y ajustes** | Cargar datos | `/datos/cargar` | `data.upload`, `sensors.manage` |
| | Calidad de los datos | `/datos/calidad` | `data.quality.view` |
| | Límites de seguridad | `/ajustes/limites` | `thresholds.manage` |
| | Laboratorio (etiqueta «Técnico») | `/laboratorio` | `models.train` |
| **Administración** | Personas | `/equipo` | `users.manage` |
| | Contactos de emergencia | `/contactos` | `stakeholders.manage` |
| | Pantallas de sala | `/pantallas` | `kiosk.manage` |
| | Registro de actividad | `/bitacora` | `audit.view` |
| **Pie del menú (siempre)** | Ayuda · Mi cuenta · Salir | | Todos |

Cambios en `app/shared/copy.py`:

```python
NAV = {
    "hoy": "Hoy", "avisos": "Avisos", "zonas": "Zonas y sensores", "historial": "Historial",
    "informes": "Informes", "resumen": "Resumen para gerencia", "confiabilidad": "Qué tan bien avisa Vigía",
    "cargar": "Cargar datos", "calidad": "Calidad de los datos", "ajustes": "Límites de seguridad",
    "laboratorio": "Laboratorio", "equipo": "Personas", "contactos": "Contactos de emergencia",
    "pantallas": "Pantallas de sala", "bitacora": "Registro de actividad", "ayuda": "Ayuda",
    "cuenta": "Mi cuenta", "salir": "Salir", "mas": "Más", "menu": "Abrir menú", "cerrar_menu": "Cerrar menú",
    "saltar": "Saltar al contenido", "volver": "Volver",
}
NAV_GROUP = {"turno": "El turno", "informes": "Informes", "datos": "Datos y ajustes", "admin": "Administración"}
```

## Pasos

### 1. Menú generado desde datos

- Crea `app/shared/navigation.py` con una lista `NAV_ITEMS` (clave, ruta, grupo, permisos requeridos, ícono desde `app/shared/icons.py`) y una función `nav_for(user) -> list[Group]`.
- `base.html` recorre esa lista. Así el menú de escritorio, el de móvil y las migas salen de la misma fuente y no se desincronizan.
- Ayuda, Mi cuenta y Salir quedan en el pie del riel para todos los roles.
- Avisos muestra un contador (`<span class="count" aria-label="3 avisos abiertos">3</span>`) con el color del aviso más grave abierto. Se actualiza con el mismo sondeo de Hoy.

### 2. Barra superior que orienta

Estructura nueva (`base.html`, bloque `topbar`):

```
[☰ móvil]  Migas: Avisos › Metano en Frente 3 Sur        [● Datos de hace 1 min]  [Preguntar] [🔔 3] [Ayuda]
```

- **Migas**: bloque `{% block breadcrumbs %}` que cada plantilla de detalle llena (aviso, sensor, modelo, página de ayuda). En pantallas de primer nivel solo se muestra el título.
- **Frescura de los datos** (viene del análisis previo, prioridad 1): helper `data_freshness()` en `app/shared/freshness.py` que devuelva `fresh` (< 5 min), `late` (5 a 15 min) o `stale` (> 15 min).
  - `fresh`: punto verde y «Datos de hace 1 min».
  - `late`: punto ámbar y «Datos con retraso: última lectura hace 9 min».
  - `stale`: franja gris a todo lo ancho bajo la barra: «No llegan datos desde hace 22 min. Lo que ves puede no ser la situación actual. Revisa la conexión de los sensores.» Y la franja de estado de Hoy pasa a «Sin datos», nunca se queda en «Normal».
- Mueve «Mi cuenta» y «Salir» al pie del menú. En la barra quedan solo avisos, preguntar y ayuda.

### 3. Encabezado de página con propósito

Amplía la macro `page_header(title, purpose, actions, help_slug)`:

- `purpose`: una frase de qué se hace aquí, desde `copy.PAGE_PURPOSE[clave]`. Ejemplos:
  - Avisos: «Aquí ves lo que necesita atención y marcas lo que ya revisaste.»
  - Zonas y sensores: «Elige una zona para ver cómo van sus gases ahora y en los próximos minutos.»
  - Informes: «Descarga un resumen en PDF o Excel para el equipo o para gerencia.»
  - Límites de seguridad: «Estos valores deciden cuándo Vigía muestra Vigilar, Actuar ya o Evacuar.»
- `help_slug`: muestra un enlace «Cómo usar esta pantalla» con ícono `ayuda` que abre `/ayuda/<slug>`.
- Una sola acción principal (`btn--primary`) por pantalla.

### 4. Primer ingreso guiado

- **Bienvenida** (diálogo `modal` de Bootstrap en la primera visita a Hoy), con el mosaico de ícono `hoy` del plan 03:
  - Título: «Bienvenido a Vigía, {nombre}»
  - Texto: «Vigía te muestra cómo están los gases en la mina y te avisa antes de que lleguen al límite. Te mostramos cómo leerlo en tres pasos.»
  - Botones: «Empezar» (primario) y «Ahora no».
- **Recorrido de 3 pasos** con globos anclados (sin librerías externas; `popover` de Bootstrap anclado a cada elemento (`bootstrap.Popover` con `trigger: "manual"`)):
  1. Franja de estado: «Esta franja resume toda la mina. Si dice Normal, no hay nada que hacer.»
  2. Niveles: «Los colores siempre van con una palabra: Normal, Vigilar, Actuar ya, Evacuar o Sin datos.» (con la leyenda)
  3. Avisos: «Cuando algo cambia, aparece aquí con qué hacer. Toca Ya lo vi para que tu equipo sepa que lo estás atendiendo.»
- Guarda que lo vio en `localStorage` con la clave `vigia.tour.v1.<user_id>`. En Ayuda agrega «Ver el recorrido otra vez».
- Gerencia ve un recorrido distinto de 2 pasos sobre Resumen e Informes. Analista, uno sobre Cargar datos y Laboratorio. Los textos van en `copy.TOUR[rol]`.
- Respeta `prefers-reduced-motion` y se puede cerrar con `Esc`. El foco vuelve al elemento que lo abrió.

### 5. Primeros pasos para administración

Si no hay sensores con lecturas, Hoy reemplaza el estado vacío por una lista de verificación (solo para quien tenga `sensors.manage` o `users.manage`):

1. Carga el primer archivo de lecturas → `/datos/cargar`
2. Revisa los límites de cada gas → `/ajustes/limites`
3. Invita a las personas del turno → `/equipo`
4. Agrega los contactos de emergencia → `/contactos`
5. Conecta la pantalla de la sala de control → `/pantallas`

Cada paso se marca hecho consultando datos reales (hay lecturas, hay usuarios además del admin, etc.). Esto sí es una secuencia, por eso va numerada.

### 6. Leyenda de niveles siempre a mano

- Componente `status_legend()` (macro nueva): los cinco niveles con ícono, palabra y una frase:
  - Normal: «Todo dentro de lo esperado.»
  - Vigilar: «Está subiendo. Mantente atento.»
  - Actuar ya: «Se espera que llegue al límite pronto. Sigue el protocolo.»
  - Evacuar: «Nivel peligroso. Saca al personal de la zona.»
  - Sin datos: «El sensor no envía lecturas. No sabemos cómo está.»
- Se muestra bajo el corte de la mina en Hoy y como ventana emergente desde cualquier insignia de estado (`popover` de Bootstrap).

### 7. Móvil

- Barra inferior fija (`nav` propia con íconos de Bootstrap Icons): Hoy, Avisos (con contador), Zonas, Más. «Más» abre el menú completo en un `offcanvas`.
- Textos desde `copy.NAV`, sin «Hoy» en duro.
- Botón de menú con el ícono `menu` (`bi-list`).

### 8. Accesibilidad de la navegación

- Enlace «Saltar al contenido» como primer elemento de `<body>` (visible al recibir foco) que apunta a `#contenido`.
- `aria-current="page"` también en la barra inferior móvil (ya está) y en las migas (último elemento).
- El aviso de inactividad de `app.js` (hoy `window.confirm`) pasa a un `modal` de Bootstrap con cuenta regresiva: «Tu sesión se cerrará en 60 s por inactividad.» Botones: «Seguir conectado» y «Salir».

## Criterios de aceptación de la parte A

- [ ] Ninguna etiqueta del menú se parece a otra («Equipos» y «Equipo» desaparecen).
- [ ] Un usuario con rol operador ve «Ayuda» en el menú.
- [ ] Todas las pantallas de detalle muestran migas y su último elemento tiene `aria-current="page"`.
- [ ] Cada pantalla tiene un `purpose` desde `copy.PAGE_PURPOSE` (prueba que recorra las rutas de la interfaz y busque `.page-head__purpose`).
- [ ] Si se detiene la carga de datos 16 minutos (simular con la fecha de la última lectura), la franja de Hoy dice «Sin datos» y aparece la franja gris de datos viejos.
- [ ] La bienvenida aparece una sola vez por usuario y el recorrido se puede repetir desde Ayuda.
- [ ] Todo el recorrido se puede hacer solo con teclado.
- [ ] No queda `window.confirm` ni `alert(` en `app/static/js`.


# Parte B: Lenguaje operativo, errores, vacíos y carga

## Objetivo

Que cada texto de Vigía le diga al operario **qué pasa y qué hacer**, en las palabras que se usan en la mina. Que ningún error deje al usuario adivinando y que ninguna pantalla vacía sea un callejón sin salida.

## Voz de Vigía

- **Directa y tranquila.** Como un supervisor con experiencia: frases cortas, verbos al inicio, sin alarmismo salvo en Evacuar.
- **Tú**, no usted (ya es así en `copy.py`).
- **Primero lo que importa:** estado, lugar, acción. Después el porqué.
- **Sin disculpas ni vaguedades** en errores: se dice qué pasó y cómo seguir.
- **Mismo nombre para la misma acción** en todo el flujo: el botón «Cerrar aviso» produce el mensaje «Aviso cerrado».

## Glosario: de lo técnico a lo operativo

Agrega estas equivalencias a `.cursor/rules/vigia-lenguaje.mdc` y úsalas en `copy.py`.

| No decir | Decir |
|---|---|
| Pronóstico, predicción | Lo que viene, lo que se espera |
| Horizonte de 6/12/18 min | En los próximos 6, 12 o 18 minutos |
| Intervalo de confianza, cuantiles | Podría estar entre X y Y |
| Umbral, threshold | Límite |
| Alerta CRITICO / ALERTA / PRECAUCION | Evacuar / Actuar ya / Vigilar |
| Reconocer alerta | Ya lo vi |
| Resolver alerta | Cerrar aviso |
| Sensor sin telemetría | Este sensor no envía datos |
| Ingesta, ETL, pipeline | Carga de datos |
| Registro de auditoría | Registro de actividad |
| Stakeholders | Contactos de emergencia |
| Kiosco | Pantalla de sala |
| Recall, tasa de detección | De cada 10 situaciones peligrosas, avisó a tiempo X |
| Falsos positivos | Avisos innecesarios |
| Lead time | Con cuántos minutos de anticipación avisa |
| Calidad de datos: «gap», «issue code» | Hueco en las lecturas, lectura con problema |
| Modelo en producción | (No se menciona fuera del Laboratorio) |

En `datos/calidad.html` hoy aparecen «Horizonte», «Ventana de N pasos», «Semántica de la lectura», «Código» y «Gravedad». Reescríbelos así: «Cuánto podemos mirar hacia adelante», «Usamos las últimas N lecturas», «Qué significa cada lectura», «Problema», «Qué tan grave es».

## Patrón de mensaje de error

Todo error tiene tres partes, en este orden:

1. **Qué pasó** (en una frase, sin culpar).
2. **Qué significa para ti** (solo si no es obvio).
3. **Qué hacer** (un botón o un enlace, no solo texto).

Componente nuevo `error_box(title, text, action_label, action_href, retry=False)` en `macros.html`, construido como tarjeta con mosaico de ícono neutro, `role="alert"` e ícono `bi-info-circle` (no usar íconos de estado para errores del sistema).

## Catálogo de mensajes

Agrega a `app/shared/copy.py` un diccionario `ERRORS` y otro `EMPTY`. Textos propuestos:

### Errores

| Clave | Cuándo | Título | Texto | Acción |
|---|---|---|---|---|
| `network` | `fetch` falla o no hay conexión | Sin conexión con Vigía | Lo que ves puede estar desactualizado. Vigía vuelve a intentar cada 30 s. | Reintentar ahora |
| `fragment` | Un fragmento htmx responde 5xx | No pudimos actualizar esta parte | El resto de la pantalla sigue funcionando. | Reintentar |
| `chart` | El gráfico no carga | No pudimos dibujar el gráfico | Las lecturas siguen en la tabla de abajo. | Reintentar |
| `session` | 401 | Tu sesión terminó | Vuelve a ingresar para seguir donde ibas. | Ingresar |
| `forbidden` | 403 | Esta pantalla no es para tu rol | Si la necesitas para tu trabajo, pídele acceso a {admin}. | Volver a Hoy |
| `not_found` | 404 | No encontramos esa página | Puede que el enlace sea viejo o que el aviso ya no exista. | Ir a Hoy · Buscar en Ayuda |
| `server` | 500 | Algo falló en Vigía | Ya quedó registrado. Si se repite, avísale al administrador con la hora: {hora}. | Volver a intentar |
| `report_failed` | Informe no se genera | No pudimos preparar el informe | Prueba con un periodo más corto o vuelve a intentar en un momento. | Volver a intentar |
| `report_empty` | Periodo sin datos | No hay datos en ese periodo | Elige otras fechas. Hay lecturas entre {desde} y {hasta}. | Usar esas fechas |
| `upload_type` | Archivo no admitido | Ese archivo no se puede cargar | Usa un archivo Excel (.xlsx) o CSV exportado del detector. | Ver ejemplo de archivo |
| `upload_columns` | Faltan columnas | Al archivo le faltan columnas | Necesitamos: fecha y hora, sensor, gas y valor. Faltan: {faltan}. | Descargar plantilla |
| `upload_size` | Archivo muy grande | El archivo pesa más de {max} MB | Divide el archivo por meses y cárgalos por separado. | — |
| `form_required` | Campo vacío | (en el campo) Escribe {campo}. | — | — |
| `form_date_range` | Fecha final antes de la inicial | (en el campo) La fecha final debe ser después del {desde}. | — | — |
| `ack_failed` | «Ya lo vi» falla | No se guardó «Ya lo vi» | Revisa la conexión y vuelve a tocar el botón. | Reintentar |

Reglas de formularios: el error va **debajo del campo**, enlazado con `aria-describedby`, el campo con `aria-invalid="true"`, y el foco se mueve al primer campo con error. Nunca se borra lo que la persona escribió.

### Cambios técnicos para los errores

- `static/js/app.js`, `PG.api`: según `res.status` y tipo de fallo, lanzar errores con `err.kind` (`network`, `session`, `forbidden`, `server`, `validation`) y el texto de `copy.ERRORS` (exponer los textos con un `<script id="vigia-copy" type="application/json">{{ copy.client_strings() | tojson }}</script>` en `base.html`). Quitar «Error de solicitud».
- Escuchar `htmx:responseError` y `htmx:sendError` en `app.js` para reemplazar el contenido del objetivo por el `error_box` de `fragment` o `network`, sin borrar la última información buena (marcarla con «Actualizado por última vez a las 10:32»).
- `static/js/charts.js`: usar `copy.CHART_ERROR` y `copy.CHART_RETRY` desde el JSON; corregir la clase `btn--ghost` (no existe) por `btn btn--quiet`.
- `static/js/pages/reports.js`: mostrar los mensajes `report_failed` y `report_empty`, deshabilitar el botón mientras se genera y cambiar su texto a «Preparando informe…».
- Páginas `errors/403.html`, `404.html`, `500.html`: usar `copy.ERRORS`, los mosaicos de ícono del plan 03, quitar `style="max-width:420px"` y, si hay sesión, mostrarlas **dentro** del marco de la app (con menú) para que el usuario no quede fuera.

## Estados vacíos

Cada vacío dice por qué está vacío y ofrece el siguiente paso. Sustituye el genérico «Sin filas» de `data_table` por un texto propio de cada tabla (parámetro `empty_text`).

| Pantalla | Título | Texto | Acción |
|---|---|---|---|
| Hoy sin avisos | No hay avisos abiertos | La mina está tranquila. Si algo cambia, aparecerá aquí con qué hacer. | — |
| Hoy sin sensores (operario) | Todavía no llegan lecturas | Cuando los detectores envíen datos, aquí verás cada zona. Avísale al administrador si esperabas verlas. | — |
| Hoy sin sensores (admin) | Lista «Primeros pasos» del esta parte A | | Cargar datos |
| Avisos con filtros sin resultados | Ningún aviso coincide | Prueba con otro nivel o con todas las zonas. | Quitar filtros |
| Avisos cerrados vacío | Aún no hay avisos cerrados | Cuando cierres un aviso, quedará aquí con su nota. | — |
| Sensor sin lecturas en el periodo | Este sensor no tiene lecturas entre {desde} y {hasta} | Su última lectura fue el {fecha}. | Ver ese día |
| Informes sin generados | Aún no has generado informes | Elige un tipo y un periodo a la izquierda. El primero tarda unos segundos. | — |
| Confiabilidad sin evaluaciones | Aún no hay suficientes situaciones para medir | Necesitamos al menos {n} situaciones evaluadas. Llevamos {k}. | — |
| Historial sin datos | No hay lecturas guardadas todavía | El historial se llena con cada carga de datos. | Cargar datos (si tiene permiso) |
| Ayuda sin resultados | No encontramos «{q}» | Prueba con otra palabra, por ejemplo «aviso» o «límite». | Ver todas las guías |
| Registro de actividad vacío | Sin actividad en este periodo | Aquí queda quién ingresó, quién vio y cerró avisos, y quién cambió límites. | — |

## Estados de carga

- Fragmentos htmx: `hx-indicator` con un esqueleto del mismo tamaño que el contenido (clase `.skeleton`, animación desactivada con `prefers-reduced-motion`). Nunca un spinner a pantalla completa.
- Botones que llaman al servidor: usan `PG.busy()` del plan 04: se deshabilitan, muestran el ícono `cargando` girando y cambian el verbo a gerundio («Guardando…», «Preparando informe…», «Cerrando aviso…»).
- Cargas de archivo: barra de progreso con las etapas de `copy.stage_label()` (ya existen) y tiempo aproximado.

## Confirmaciones y mensajes de éxito

- `toast` de Bootstrap (`role="status"`, 4 s, cerrable) para acciones reversibles: «Marcado como visto», «Informe listo», «Límite guardado».
- `modal` de confirmación solo para lo que no se deshace o es grave:
  - Cerrar un aviso de **Evacuar**: «¿Cerrar el aviso de Evacuar en {zona}? Confirma que la zona ya está ventilada y medida en sitio.» Nota de cierre obligatoria.
  - Cambiar un límite: muestra antes y después («Metano: Actuar ya pasa de 1,0 % a 1,2 %») y quién queda registrado.
  - Revocar una pantalla de sala o desactivar a una persona.

## Microtexto de los avisos

La tarjeta de aviso hoy encadena «Ahora · Esperado · Límite» con puntos medios. Cámbiala por tres datos etiquetados en fila, que se leen mejor:

```
Ahora        En 10 min      Límite
0,72 %       1,05 %         1,0 % (Actuar ya)
```

Y separa con títulos cortos: «Por qué avisamos» y «Qué hacer». El «Qué hacer» va primero visualmente (con fondo suave del estado) porque es lo que el operario necesita.

## Prueba de guardia para textos en duro

Crea `tests/guards/test_no_literal_strings_in_templates.py`:

- Recorre `app/templates/**/*.html` (excepto `laboratorio/` y `_componentes.html`).
- Quita etiquetas, expresiones `{{ }}` y `{% %}`, atributos que no sean `aria-label`, `placeholder`, `title` y `alt`.
- Falla si queda una palabra de 3 o más letras. Así se obliga a usar `copy.py`.

Y amplía `tests/unit/test_ux_language.py` para que revise `ERRORS`, `EMPTY`, `PAGE_PURPOSE` y `TOUR` contra `FORBIDDEN_TERMS`.

## Criterios de aceptación de la parte B

- [ ] `test_no_literal_strings_in_templates.py` pasa.
- [ ] Desconectar la red con Hoy abierto muestra «Sin conexión con Vigía» y conserva la última información con su hora.
- [ ] Forzar un 500 en `/fragmentos/hoy` muestra el error en ese bloque, no una pantalla rota.
- [ ] Cada tabla tiene su propio texto de vacío; «Sin filas» no aparece en ninguna parte.
- [ ] Cerrar un aviso de Evacuar sin nota no es posible.
- [ ] Ningún texto visible al operario contiene términos de `FORBIDDEN_TERMS`.

# Plan 27.7: Rediseño de todas las pantallas e informes

> Instrucción para el agente de Cursor: este plan cubre **todas** las vistas de la aplicación. Trabaja pantalla por pantalla en el orden de la tabla. Para cada una: rehaz la plantilla con los componentes del plan 04, aplica movimiento del plan 05 y textos del plan 06, y comprueba los criterios de esa pantalla antes de pasar a la siguiente. Los mockups de `mockups/vigia-design-kit` **ya no son la referencia**: este plan manda.

## Principios de composición

- **Una protagonista por pantalla** y, en ella, una sola acción principal.
- **Alineación a la izquierda**, cifras a la derecha en tablas.
- **Rejilla de 12 columnas de Bootstrap** (`container-fluid` con `max-width: var(--content-max)`, `row g-4`).
- **Encabezado de página uniforme** (macro `page_header` del plan 06): migas, título, propósito en una frase, acción principal a la derecha, enlace «Cómo usar esta pantalla».
- **Vigía apoya, no decide.** En toda pantalla con avisos, un pie discreto: «Vigía es una herramienta de apoyo. Ante cualquier duda, sigue el protocolo de la mina y la medición en sitio.» (`copy.SUPPORT_NOTE`).
- **Sin estilos en línea**, sin tarjetas anidadas, sin textos en duro.

## Inventario de vistas

| # | Ruta | Plantilla | Quién | Protagonista nueva | Prioridad |
|---|---|---|---|---|---|
| 1 | `/` (Hoy) | `dashboard/hoy.html`, `_hoy_inner.html` | Operación | Franja de estado + corte 3D de la mina | Alta |
| 2 | `/avisos` | `alerts/list.html` | Operación | Lista de avisos por gravedad | Alta |
| 3 | `/avisos/{id}` | `alerts/detail.html` | Operación | Bloque «Qué hacer» | Alta |
| 4 | `/zonas` | `sites/list.html` | Operación | Zonas por nivel de la mina | Alta |
| 5 | `/zonas/{id}` | `sites/detail.html` | Operación | Estado de la zona y sus gases | Alta |
| 6 | `/sensores/{id}` | `sites/sensor_detail.html` | Operación | Gráfico «ahora y lo que viene» | Alta |
| 7 | `/historial` | `historial.html` | Operación | Gráfico del periodo con avisos marcados | Media |
| 8 | `/turno` | `operacion/turno.html` | Operación | Revisión de un turno pasado | Media |
| 9 | `/informes` | `reports/index.html` | Informes | Elegir informe con vista previa | Alta |
| 10 | `/resumen` | `dashboard/ejecutivo.html` | Gerencia | Cifras del periodo con comparación | Alta |
| 11 | `/confiabilidad` | `dashboard/confiabilidad.html` | Gerencia, analista | «De cada 10, avisó a tiempo X» | Media |
| 12 | `/datos/cargar` | `ingestion/panel.html` | Analista, admin | Zona de arrastre y progreso por etapas | Media |
| 13 | `/datos/calidad` | `datos/calidad.html` | Analista | Cobertura por sensor | Media |
| 14 | `/ajustes/limites` | `ajustes/limites.html` | Admin | Tabla de límites por gas con antes y después | Media |
| 15 | `/laboratorio` y subpáginas | `laboratorio/*.html` | Analista | Catálogo de modelos (área técnica) | Media |
| 16 | `/equipo` | `users/list.html` | Admin | Personas con rol y zonas | Media |
| 17 | `/roles` | `roles/list.html` | Admin | Roles y permisos en lenguaje claro | Baja |
| 18 | `/contactos` | `stakeholders/list.html` | Admin | Contactos de emergencia y qué reciben | Media |
| 19 | `/pantallas` | `kiosk/list.html` | Admin | Pantallas de sala conectadas | Baja |
| 20 | `/bitacora` | `audit/list.html` | Auditor, admin | Línea de tiempo de actividad | Baja |
| 21 | `/mi-cuenta` | `profile/index.html` | Todos | Datos, seguridad, preferencias | Media |
| 22 | `/ayuda`, `/ayuda/{slug}` | `ayuda/*.html` | Todos | Buscador y guías | Media |
| 23 | `/sala` | `sala.html` | Pantalla de sala | Estado a pantalla completa | Alta |
| 24 | `/ingresar`, `/recuperar`, `/invitar` | `auth/*.html` | Público | Formulario con imagen 3D | Alta |
| 25 | 403, 404, 500 | `errors/*.html` | Todos | Mensaje y salida clara | Alta |
| 26 | `/_componentes` | `_componentes.html` | Solo local | Catálogo del plan 04 | Media |

Plantillas heredadas que se **borran** (no las usa ninguna ruta o solo redirigen): `ml/*.html`, `dashboard/operador.html`, `home.html`, `partials/_kpi_card.html`, `partials/_risk_badge.html`, `partials/_alerts_table.html`, `partials/_metric_gate.html` (si `laboratorio/zoo.html` deja de importarla), `stakeholders/interesado_alertas.html`. Confirma con `grep -rn "<nombre>" app` antes de borrar cada una.

---

## 1. Hoy

```
┌ Franja de estado ─────────────────────────────────────────────────────────────┐
│ [mosaico] Dos zonas necesitan atención                          10:35         │
│           En Frente 3 Sur el metano podría llegar al límite     mar 9 dic     │
│           en unos 7 minutos. El resto de la mina está normal.   Datos de hace 1 min│
└───────────────────────────────────────────────────────────────────────────────┘
┌ La mina ahora (corte 3D) ─────────────────────────┐ ┌ Avisos abiertos (3) ─────┐
│                                                   │ │ ▌Actuar ya · hace 2 min  │
│      [escena 3D con niveles, galerías y zonas]    │ │  Metano en Frente 3 Sur  │
│                                                   │ │  [Ver qué hacer] [Ya lo vi]│
│ Leyenda: Normal · Vigilar · Actuar ya · Evacuar · │ │ ▌Vigilar · hace 14 min   │
│          Sin datos                                │ │  ...                     │
└───────────────────────────────────────────────────┘ │ Ver los 3 avisos         │
┌ Frente 3 Sur: ahora y en los próximos 12 min ─────┐ └──────────────────────────┘
│ [gráfico]                                         │ ┌ Tu turno ────────────────┐
│ Gas      Ahora   En 12 min  Última hora  Estado   │ │ 3 avisos · 1 atendido    │
│ Metano   0,72 %  1,05 %     ╱╲╱──        Actuar ya│ │ 3 min hasta «Ya lo vi»   │
└───────────────────────────────────────────────────┘ └──────────────────────────┘
```

- Rejilla: `col-xl-8` (mina y detalle) + `col-xl-4` (avisos y turno); en tableta, avisos arriba a ancho completo.
- La frase de la franja se arma en `dashboard/service.py` con `copy.banner_sentence(...)`, nunca en la plantilla.
- Tocar una zona en la escena 3D o en la lista cambia el bloque de detalle con htmx (`hx-get="/fragmentos/zona/{id}"`, ruta nueva) sin recargar.
- Si los datos tienen más de 15 minutos, la franja pasa a «Sin datos» (plan 06, parte A).
- Criterios: se responde en 10 s «¿está todo bien?, ¿dónde?, ¿qué hago?»; los botones «Ya lo vi» funcionan también después de cada refresco (ver plan 08, fallo F2).

## 2. Avisos

- Pestañas `nav-pills` Abiertos / Vistos / Cerrados con contador.
- Filtros en una sola fila: niveles como `btn-check` (Vigilar, Actuar ya, Evacuar, una vez cada uno), zona y origen como `form-select`. Se aplican al cambiar (htmx) y conservan los demás. «Quitar filtros» visible cuando hay alguno.
- Lista `list-group` ordenada por gravedad y hora; avisos históricos agrupados bajo «Históricos: no son del turno de hoy».
- Paginación de Bootstrap.

## 3. Ficha de aviso

- Migas: Avisos › Metano en Frente 3 Sur.
- Encabezado con insignia grande, título y hora relativa.
- **«Qué hacer»** inmediatamente después, en un panel con el fondo suave del estado, texto en `--fs-h2`, y los botones «Ya lo vi» (secundario) y «Cerrar aviso» (principal; crítico si es Evacuar, con `modal` y nota obligatoria).
- Tres cifras en fila: Ahora, En N min, Límite.
- Gráfico; «Por qué avisamos»; línea de tiempo (creado, visto por, cerrado por) con puntos y horas.
- «De dónde sale este aviso» en un `accordion` cerrado, solo para analista, auditor y admin.

## 4. Zonas

Hoy esta pantalla muestra **detectores** y enlaza a `/equipos/{id}`, que no existe (fallo F1 del plan 08). Rehazla:

- Lista de **zonas** agrupadas por nivel de la mina (Superficie, Manto 1, Manto 2…), cada una como tarjeta interactiva con inclinación 3D: estado, nombre, gases con lectura y hora de la última lectura. Enlace a `/zonas/{id}`.
- Interruptor «Solo las que necesitan atención».
- Los detectores (instrumentos) pasan a una pestaña «Detectores» dentro de la ficha de zona, sin ruta propia.
- Elimina el alias `/equipos` del router (o redirígelo con 301 a `/zonas`).

## 5. Ficha de zona

- Migas: Zonas › Frente 3 Sur.
- Franja pequeña con el estado de la zona.
- Pestañas: Gases (tabla de gases con minigráficos, cada fila enlaza a `/sensores/{id}`), Detectores, Avisos de la zona.

## 6. Ficha de sensor

- Título «Metano en Frente 3 Sur»; código del sensor como dato secundario.
- Control segmentado (`btn-group` con `btn-check`) 24 h / 7 días / 30 días.
- Gráfico grande con límites etiquetados; debajo, tabla de lecturas paginada (20 filas).

## 7. Historial

- Filtros: zona, gas y periodo (atajos + personalizado). «Ventana» pasa a «Periodo».
- Gráfico de serie con los avisos del periodo marcados como puntos del color de su nivel; al tocar uno, abre el aviso.
- Estado inicial (sin zona elegida): mosaico de ícono y «Elige una zona para ver cómo se comportaron sus gases.»

## 8. Revisar un turno

Hoy siempre muestra el mismo estado vacío. Opción mínima: selector de fecha y turno (mañana, tarde, noche) que muestra los avisos de ese turno y el gráfico de cada zona afectada; si no hay datos de esa fecha, decirlo con la fecha de la última lectura disponible. Si no se implementa ahora, **quita la ruta del menú** para no mostrar una pantalla que no hace nada.

## 9. Informes

Ver la sección **Informes** al final de este plan.

## 10. Resumen para gerencia

- Cuatro cifras con comparación contra el periodo anterior (avisos, Evacuar, tiempo hasta «Ya lo vi», zona con más avisos).
- Gráfico de avisos por día apilado por nivel; ranking de zonas en barras horizontales.
- Selector de periodo (7, 30, 90 días).
- Acción principal: «Descargar informe para gerencia».

## 11. Confiabilidad

- Pictograma de 10 casillas («De cada 10 situaciones peligrosas, Vigía avisó a tiempo 9»), anticipación media en grande con frase, y lista de situaciones no avisadas con fecha y zona.
- Nota honesta con el tamaño de la muestra y el recordatorio de herramienta de apoyo.

## 12. Cargar datos

- Zona de arrastre grande (plan 04), lista de archivos elegidos, botón principal «Cargar».
- Progreso por etapas con `progress` y los textos de `copy.stage_label()`.
- Resultado: tarjeta con lecturas cargadas, rechazadas (con motivo en lenguaje claro) y enlace a Calidad de los datos.
- Historial de cargas como tabla.

## 13. Calidad de los datos

- Cifras: sensores con datos al día, sensores con huecos, lecturas rechazadas.
- Tabla de cobertura por sensor con barra de porcentaje.
- Problemas detectados con lenguaje claro (plan 06, glosario).

## 14. Límites de seguridad

- Tabla por gas con los tres límites (Vigilar, Actuar ya, Evacuar) y su unidad, editable en fila.
- Al guardar, `modal` con antes y después y advertencia de que quedará registrado.
- Referencia normativa visible: «Valores de referencia del Decreto 1886 de 2015» (`copy.LIMITS_SOURCE`).

## 15. Laboratorio (área técnica)

- Banda superior `.tech-zone` y aviso «Área técnica».
- Catálogo de modelos en tabla con insignias de estado del modelo (neutras, **no** colores de gas).
- **Las 7 subpáginas** `/laboratorio/por-que-gano`, `/contra-realidad`, `/curva`, `/calibracion`, `/que-mira`, `/ficha` y `/resultados` hoy muestran la misma plantilla genérica con otro título. Unifícalas en una sola página `/laboratorio/resultados` con pestañas; redirige las demás con 301 a la pestaña correspondiente (`/laboratorio/resultados#calibracion`). Las pestañas sin datos muestran un vacío honesto.

## 16 a 20. Administración (Personas, Roles, Contactos, Pantallas, Registro)

- Tablas con `table-hover align-middle`, búsqueda arriba y acción principal («Invitar persona», «Agregar contacto», «Conectar pantalla»).
- Acciones por fila en un `dropdown` (⋯) con las acciones secundarias; las destructivas al final, separadas y con `modal` de confirmación.
- Personas: avatar con iniciales, rol como insignia neutra, zonas asignadas como chips.
- Roles: permisos explicados en frases («Puede cerrar avisos», «Puede cambiar límites»).
- Contactos: qué niveles recibe cada contacto y por qué canal, con íconos.
- Registro de actividad: línea de tiempo agrupada por día con `copy.audit_phrase`.

## 21. Mi cuenta

Pestañas: Datos, Seguridad (contraseña, verificación en dos pasos, sesiones abiertas), Preferencias (tema Claro / Noche / Automático, reducir animaciones, sonido y notificaciones de avisos).

## 22. Ayuda

- Buscador grande arriba, guías por rol en tarjetas, preguntas frecuentes en `accordion`, «Ver el recorrido otra vez».
- Guía «Qué significa cada nivel» enlazada desde todas las insignias.

## 23. Sala de control

Tema oscuro, corte 3D a pantalla completa, franja de estado en `--fs-kiosk`, avisos activos abajo. Sonido reevaluado en cada actualización (no solo al cargar). Sin datos viejos: franja Sin datos.

## 24. Ingresar, recuperar, invitar

Plan 05, tarea 6. Errores bajo el campo. Recuperar e Invitar con el mismo panel visual.

## 25. Errores 403, 404 y 500

Dentro del marco de la app si hay sesión (con menú), mosaico de ícono, mensaje del catálogo del plan 06 y dos salidas (Volver a Hoy, Ayuda).

---

## Informes (pantalla y PDF)

### Pantalla `/informes`

- Tarjetas seleccionables por tipo (Avisos del periodo, Resumen para gerencia, Qué tan bien avisa Vigía), cada una con una frase de para qué sirve.
- Periodo con atajos (7 días, 30 días, este mes) y personalizado validado.
- **Vista previa** con htmx (`/fragmentos/informes/previa?tipo=&desde=&hasta=`, ruta nueva): las cifras que tendrá el informe. Sin datos: mensaje `report_empty` y descarga deshabilitada.
- Botones «Descargar PDF» (principal) y «Descargar Excel».
- Informes anteriores en tarjetas.

### PDF: página 1 «De un vistazo»

- Banda de título con barra lateral en agua de páramo, periodo y sitio.
- Frase resumen generada desde los datos (`modules/reports/narrative.py`): «En noviembre hubo 14 avisos, 5 menos que en octubre. Frente 3 Sur concentró la mitad.»
- Cuatro cifras grandes con comparación contra el periodo anterior.
- Avisos por día apilados por nivel (colores de estado con leyenda que incluye la palabra).
- Zonas con más avisos en barras horizontales ordenadas (color de marca).
- «Qué conviene revisar»: hasta 3 observaciones con reglas simples.
- Pie: «Vigía es una herramienta de apoyo a la seguridad minera.» + generado por, fecha y página.

### PDF: páginas siguientes «Detalle»

Tabla agrupada por zona con subtotales e insignias de nivel; máximo 200 filas (el resto en Excel).

### Componentes nuevos en `pdf_theme.py`

`cover_band`, `lead`, `kpi_row`, `stacked_bars_by_day`, `hbar_ranking`, `pictogram`, `level_chip`, `observations`, `page_frame`. Colores desde `design_tokens.py` y fuentes Plex (plan 03).

### Excel

Título «Vigía · Resumen para gerencia», encabezados en `0E5A6B` con texto blanco, filas alternas `EBF0ED`, filtros, encabezado congelado, columna de nivel con relleno suave del estado, hoja «Por día» con gráfico de barras apiladas. Términos: avisos, tiempo hasta cerrar, Sin dato. Hoy dice «Plataforma Gases» con verde `0E9F6E`: eliminar.

### Criterios de los informes

- [ ] La primera página responde qué pasó, comparado con antes, dónde y qué revisar.
- [ ] Ningún gráfico tiene etiquetas giradas; los niveles llevan palabra además de color.
- [ ] `grep -rn "Plataforma Gases\|0E9F6E\|N/D" app/modules/reports` vacío.
- [ ] La vista previa bloquea la descarga si no hay datos.

## Criterios de aceptación del plan

- [ ] Las 26 vistas del inventario usan el encabezado uniforme, componentes del plan 04 y textos de `copy.py`.
- [ ] Las plantillas heredadas listadas se borraron y ninguna ruta las usa.
- [ ] El recorrido automático del plan 08 pasa por todas las rutas sin 404 ni 500.

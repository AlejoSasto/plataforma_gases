# Plan 04: todas las pantallas, internas y externas

> **Para Cursor.** Aplica el sistema del plan 02 y los componentes del plan 03 a **cada** vista de la lista. Trabaja una pantalla a la vez:
>
> 1. lee la plantilla;
> 2. reestructúrala según su ficha;
> 3. quita todo `style="…"` y cadenas sueltas;
> 4. toma una captura a 390 y a 1440 px (script del plan 08);
> 5. marca la casilla.
>
> No dejes ninguna vista con la apariencia vieja.

## 1. Principios para que no quede amontonado

1. **Lo urgente arriba y una sola vez.** Cada pantalla responde primero a su pregunta principal; el detalle va después o en un modal.
2. **Agrupar antes que listar.** Nunca más de 12 filas visibles sin agrupar, paginar o plegar.
3. **Nada repetido.** Un mensaje aparece en un solo lugar (ver B10). Las filas con el mismo texto de relleno se eliminan.
4. **Una acción principal verde por pantalla.** Las demás son secundarias o enlaces.
5. **Alineación a una línea izquierda común** (plan 02 §5). Las tarjetas de una fila miden lo mismo.
6. **Altura objetivo:** Hoy en escritorio cabe en 1,5 pantallas (≤ 1.400 px a 1440×900) y en móvil en ≤ 3.000 px. Hoy mide 4.146 y 7.450 px.

## 2. Plantilla común (`base.html`)

**Cinta lateral (escritorio ≥ 992 px):**

- Fondo blanco y logotipo con fondo `--c-bosque`.
- El enlace activo tiene una barra izquierda de 3 px en verde, fondo `--c-bosque-50` y texto en verde.
- Grupos:
  - "El turno": Hoy, Avisos, Zonas y equipos, Tablero (nuevo, plan 05), **Preguntar** (nuevo, plan 07).
  - "Informes".
  - "Datos y ajustes".
  - "Administración".
- La cinta se puede contraer a solo iconos (estado guardado en `localStorage`).

**Barra superior:**

- Migas de pan y la frescura corta ("Datos hasta 31/03/2023 14:42" o "Hace 2 min").
- Botón **Preguntar** con icono y texto en escritorio (plan 07).
- Campana con contador y ayuda.
- La franja de frescura larga solo aparece si el estado es `stale` y tiene un botón que abre M6.

**Barra inferior (móvil < 992 px):**

- Hoy, Avisos, Zonas, Preguntar, Más.
- Altura de 64 px.
- El contenido lleva `padding-bottom: calc(64px + env(safe-area-inset-bottom))`, para que nada quede tapado (en la captura móvil la barra se monta sobre una tarjeta).

**Pie:** la frase "Vigía es una herramienta de apoyo…" va una sola vez en el pie de `base.html`, en 13 px. Quítala de cada pantalla.

## 3. Fichas por pantalla

### 3.1 Hoy (`dashboard/hoy.html`, `_hoy_inner.html`, `_hoy_zone_detail.html`)

Escritorio:

```
┌──────────────────────────────────────────────────────────────────────┐
│ [curvas de nivel tenues]  Hoy en la mina              [Abrir tablero]│
│ Estado general: ● Actuar ya — 1 zona necesita atención               │
│ Datos hasta 31/03/2023 14:42 · Turno de la mañana                    │
├───────────────┬───────────────┬───────────────┬──────────────────────┤
│ Avisos        │ Zonas en      │ Equipos sin   │ Próximo cambio       │
│ abiertos  4   │ atención  1   │ datos     2   │ en 10 min: CO ↑      │
├───────────────┴───────────────┴──────┬────────┴──────────────────────┤
│ Avisos abiertos (lista compacta,     │ La mina ahora (3D, 5 col)     │
│ 3 visibles + "Ver los 4"; clic = M1) │ pins por estado, clic = M3    │
│ (7 col)                              │ leyenda compacta debajo       │
├──────────────────────────────────────┴───────────────────────────────┤
│ Zonas  [filtro: Todas | Con atención]  [Agrupar por: Zona | Gas]      │
│ ▸ Zona principal   ● Actuar ya   12 equipos  CO 38 ppm (límite 25)   │
│ ▾ Zona norte       ● Normal       8 equipos                          │
│     Gas       Ahora   En 10 min   Límite   Estado    Equipo          │
│     CO        12 ppm  14 ppm      25 ppm   ● Normal  Equipo 0001     │
│     …(máx. 8 filas; "Ver los 20 equipos de la zona")                 │
└──────────────────────────────────────────────────────────────────────┘
```

Cambios concretos:

1. **Cabecera de estado.** Una franja con curvas de nivel. El estado general se muestra con un chip grande con icono y palabra (M2 al pulsar), además de una frase. Reemplaza la tarjeta "Una zona necesita atención" y sus tres textos repetidos.
2. **Cuatro KPI en una fila** (`row-cols-2 row-cols-lg-4`). Cada uno lleva a su filtro.
3. **Avisos abiertos:** lista compacta (una línea por aviso: chip, gas, zona, valor/límite y hora), de máximo 3. Clic abre M1. Si no hay avisos, aparece el estado vacío verde "Todo en orden".
4. **3D a la derecha**, a la misma altura que la lista (ver plan 05).
5. **Tabla de sensores agrupada por zona** (`<details>` por zona o acordeón Bootstrap).
   - Las zonas con atención van abiertas y primero; las normales, cerradas.
   - Dentro de cada zona, una fila por **gas y equipo** con las columnas Ahora, En 10 min, Límite y Estado.
   - **Se elimina** la columna de texto "Por ahora mostramos solo lo que marcan los sensores". Si no hay pronóstico, la columna "En 10 min" no aparece y una sola nota bajo la tabla lo explica.
   - Opción "Agrupar por gas".
   - Clic en una fila abre M3.
6. **Leyenda de estados ("La mina ahora"):** pasa a ser una fila de 5 chips pequeños bajo el 3D (cada uno abre M2). Ya no es una tarjeta de 400 px.
7. **Sondeo:** solo se recargan los KPI, la lista de avisos y los valores de la tabla (`hx-select` por región), no toda la página. Sin esqueleto en las recargas (plan 03 B4).

En móvil, el orden es: estado general, KPI (2×2), avisos, zonas (acordeón) y 3D. El 3D va al final y se carga solo cuando entra en pantalla (`IntersectionObserver`).

### 3.2 Avisos (`alerts/list.html`) y detalle (`alerts/detail.html`)

**Lista:**

- Pestañas "Abiertos / Vistos / Cerrados" con contador.
- Barra de filtros: zona, gas, nivel y fechas.
- Tabla en escritorio y tarjetas compactas en móvil.
- Clic en una fila abre M1; "Ver detalle" lleva a la página.
- Los filtros arreglados en B6.

**Detalle**, en dos columnas (8/4):

- **Izquierda:**
  - cabecera con chip de nivel y título "Gas · Zona" (nunca "nan");
  - fila de cifras (`metric_row`);
  - "Qué hacer" en un recuadro del color suave del estado, con el texto en `--text` (no en color de estado);
  - gráfico de las últimas lecturas más el pronóstico, con la línea del límite (B12);
  - "Por qué avisamos".
- **Derecha:** línea de tiempo (creado, visto por, cerrado por, notas) y equipo afectado (M3).
- **Acciones** en una barra pegajosa abajo en móvil: "Ya lo vi" (secundario) y "Cerrar aviso" (principal, M8).

### 3.3 Zonas y equipos (`sites/list.html`, `sites/detail.html`, `sites/sensor_detail.html`)

- **Lista de zonas:** rejilla de tarjetas (`row-cols-1 md-2 xl-3`). Cada tarjeta muestra el nombre (Lora), un chip de estado, el número de equipos, el gas peor con valor/límite y una mini barra de equipos por estado. Filtro "Solo con atención".
- **Detalle de zona:** pestañas Gases / Equipos / Avisos (ya existen). El nombre de la zona es editable para admin (B9).
- **Detalle de equipo:**
  - selector de rango (24 h, 7 días, 30 días o fechas) con `aria-pressed`;
  - un gráfico por gas en pequeños múltiplos de 2 columnas, cada uno con su límite;
  - tabla de últimas lecturas plegada.
- **Permisos:** el operador recibe 403 en `/sensores/{id}`. Si el operador no debe ver el detalle, sus enlaces llevan a M3, que sí puede ver.

### 3.4 Historial (`historial.html`)

Se integra con el Tablero (plan 05). `/historial` redirige a `/tablero?vista=historial`, o se queda como vista simple que usa la misma barra de filtros por fechas. Elige la primera opción y deja la redirección 301.

### 3.5 Turno (`operacion/turno.html`)

Resumen de un turno: selector de turno (fecha y turno), avisos de ese turno en línea de tiempo, KPI y botón "Descargar resumen del turno" (B3).

### 3.6 Informes (`reports/index.html`)

Dos columnas (7/5):

- **Izquierda:** "Nuevo informe".
  - Tipo en tarjetas-radio grandes (icono y una línea de descripción).
  - Periodo con botones rápidos y fechas.
  - Vista previa (botón "Vista previa", que abre M5).
  - Botones "Descargar PDF" y "Descargar Excel".
- **Derecha:** "Informes generados", tabla con descarga directa (B3).

Corrige B5 primero.

### 3.7 Resumen para gerencia (`dashboard/ejecutivo.html`)

- 4 KPI con M4 (B13).
- Gráfico de avisos por día (barras apiladas por nivel).
- Gráfico de zonas con más avisos (barras horizontales; si hay una sola zona, una tarjeta con la cifra en vez de una barra solitaria).
- Gráfico "Tiempo hasta cerrar" por semana.
- Botón principal "Descargar informe para gerencia".

### 3.8 Qué tan bien avisa Vigía (`dashboard/confiabilidad.html`)

- KPI de recall, precisión, F1 y anticipación, cada uno con su meta de la tesis y un indicador cumple/no cumple (icono y palabra) y M4.
- Matriz de confusión como cuadrícula 2×2 legible.
- Nota honesta cuando no hay suficientes eventos (por ejemplo, CH₄ con un episodio).

### 3.9 Datos: cargar y calidad (`ingestion/panel.html`, `datos/calidad.html`)

- **Cargar:** zona de arrastre con borde punteado de 1 px y radio de 4 px.
  - Barra de progreso real durante la subida, más los pasos del ETL (validar, limpiar, cargar) como una lista que se marca.
  - Al final, un resumen con el botón "Ver calidad".
- **Calidad:** KPI de filas válidas, huecos y duplicados; tabla de problemas agrupada por tipo.

### 3.10 Límites de seguridad (`ajustes/limites.html`)

Tabla por gas (Vigilar, Actuar ya y Evacuar) con su fuente normativa. Edición en línea con confirmación M8. Solo roles con permiso (B4).

### 3.11 Laboratorio (`laboratorio/*.html`)

- Mantén las pestañas.
- Arregla B1.
- Cada métrica usa M4.
- Las tablas de modelos tienen columnas fijas (modelo, estado, recall, precisión, F1 y fecha).
- "Entrenar" muestra progreso con B2 y luego un toast.
- Marca "Técnico" solo en la cinta.

### 3.12 Personas, roles, contactos, pantallas de sala y registro de actividad

(`users/list.html`, `roles/list.html`, `stakeholders/list.html`, `kiosk/list.html`, `audit/list.html`)

- El mismo patrón: cabecera, barra de filtros/búsqueda, tabla con acciones en un menú "⋯" (dropdown) y "Invitar / Agregar" como botón principal.
- Las acciones destructivas pasan por M8.
- Estas son las pantallas que aún tienen `style="` y textos sueltos: límpialas.

### 3.13 Ayuda (`ayuda/index.html`, `ayuda/page.html`)

- **Índice:** buscador grande y tarjetas por tema.
- **Página:** texto en Lora a 17 px, 68 caracteres por línea; índice lateral pegajoso en escritorio; "¿Te sirvió?" al final; botón "Preguntar sobre esto" (abre el asistente con el contexto, plan 07).

### 3.14 Mi cuenta (`profile/index.html`)

Datos personales (B8), cambio de contraseña, sesiones activas (con M8 al cerrar) y preferencias: tema claro/oscuro, sonido de avisos críticos y volver a ver la bienvenida.

### 3.15 Sala / kiosco (`sala.html`)

- Tema oscuro, sin cinta ni barras.
- Cifras grandes en Plex (Lora solo en el nombre de zona).
- Rejilla de zonas a pantalla completa.
- Franja de aviso crítico a todo lo ancho con sonido opcional (plan 08).
- Indicador "La pantalla no se actualiza desde hace 5 min" (`copy.kiosk_stale`).

### 3.16 Vistas externas

**Ingresar, recuperar e invitar** (`auth/login.html`, `auth/recuperar.html`, `auth/invitar.html`):

- Dos columnas en escritorio:
  - **izquierda:** franja `--c-bosque` con `curvas-nivel.svg` en blanco al 14 %, el logotipo, "Vigía" en Lora de 40 px y una frase: "Gases bajo control, turno a turno.";
  - **derecha:** formulario sobre blanco, de 400 px de ancho.
- En móvil, la franja se reduce a una cabecera de 160 px.
- Se elimina `login-hero.svg`.
- Botón "Ingresar" verde con estado ocupado ("Ingresando…").
- Mostrar/ocultar contraseña.
- Errores bajo el campo.

**Errores 403, 404 y 500** (`errors/*.html`):

- Una sola plantilla `errors/_page.html`: curvas de nivel tenues, código en Lora de 64 px, explicación en una frase y dos botones ("Volver a Hoy" y "Ir a ayuda").
- Elimina las ilustraciones viejas.
- El 500 muestra el identificador de la petición para soporte.

### 3.17 Plantillas huérfanas (no las usa ninguna ruta)

`dashboard/operador.html`, `home.html`, `ml/compare.html`, `ml/model_detail.html`, `ml/models.html`, `ml/train.html` y, por confirmar, `stakeholders/interesado_alertas.html`.

1. Confirma con `grep -rn "<nombre>" app` que nadie las usa.
2. Bórralas.
3. Si las rutas en inglés (`/ml/models`, `/executive`, etc.) solo redirigen, déjalas como 301.

## 4. Lista de control de vistas

Marca cada vista solo cuando cumpla las cinco condiciones:

- Lora en el título.
- Botón principal verde.
- Radios ≤ 4 px.
- Sin `style=`.
- Sin desbordes a 390 px.

**El turno**

- [ ] Hoy
- [ ] Avisos (lista)
- [ ] Detalle de aviso
- [ ] Zonas
- [ ] Detalle de zona (3 pestañas)
- [ ] Detalle de equipo
- [ ] Turno
- [ ] Tablero (nuevo)
- [ ] Preguntar (nuevo)

**Informes**

- [ ] Informes
- [ ] Resumen para gerencia
- [ ] Confiabilidad

**Datos, ajustes y laboratorio**

- [ ] Cargar datos
- [ ] Calidad
- [ ] Límites
- [ ] Laboratorio (resultados, entrenar, comparar, detalle y sus subvistas)

**Administración**

- [ ] Personas
- [ ] Roles
- [ ] Contactos
- [ ] Pantallas de sala
- [ ] Registro de actividad

**Otras internas**

- [ ] Ayuda (índice y página)
- [ ] Mi cuenta
- [ ] Sala/kiosco

**Externas**

- [ ] Ingresar
- [ ] Recuperar
- [ ] Invitar
- [ ] 403
- [ ] 404
- [ ] 500

**Componentes**

- [ ] `/_componentes` (catálogo actualizado con todo lo del plan 03)

## 5. Prueba: `tests/e2e/test_vistas_diseno.py`

Para cada ruta de la lista de control (con el rol que puede verla), comprueba con `page.evaluate`:

- `getComputedStyle(h1).fontFamily` empieza con `"Lora"`.
- `.btn-primary`, si existe, tiene `background-color` igual a `rgb(31, 90, 61)`.
- Ningún elemento visible tiene un `border-top-left-radius` mayor que 4 px, salvo `.dot`, `.avatar` y `.badge-dot`.
- Ningún texto visible es "nan", "None" ni "undefined".

```js
() => {
  const bad = [];
  for (const el of document.querySelectorAll("body *")) {
    if (!el.offsetParent || el.matches(".dot,.avatar,.badge-dot,.dot-live,.rounded-circle")) continue;
    const r = parseFloat(getComputedStyle(el).borderTopLeftRadius);
    if (r > 4) bad.push(el.tagName + "." + el.className);
  }
  return bad.slice(0, 20);
}
```

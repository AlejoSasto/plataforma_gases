# Plan 06: informes PDF y Excel

> **Para Cursor.** Rehaz la presentación de los archivos que genera Vigía: `app/modules/reports/pdf_theme.py`, `generator.py`, `assistant_pdf.py` y `_assistant_xlsx` en `service.py`. No cambies qué datos calcula cada informe (salvo lo indicado); cambia cómo se ven y cómo se leen.

## Diagnóstico de los archivos actuales

Generados el 9 dic 2026 con los datos de prueba.

**PDF:**

- El título está duplicado ("Resumen para gerencia" y luego "Avisos del periodo").
- La zona dice "nan" y los equipos aparecen por serial.
- La sección "Lecturas por gas" está vacía ("Sin lecturas en el periodo"), aunque el periodo sí tiene lecturas, porque se consulta por `now()` y no por el rango de datos.
- El eje Y de conteos tiene decimales (0,5, 1,5).
- "Avisos por zona" es una sola barra.
- El KPI "Sin cierres en el periodo" es una frase metida en una casilla de cifra.
- La portada es una banda oscura sin identidad.
- El resumen no tiene la página "De un vistazo" (`copy.GLANCE` existe pero no se usa).

**Excel:**

- Una hoja con celdas sueltas ("Total de avisos: 4" como texto).
- Sin tabla con filtros y sin formato de número o fecha.
- Columnas con el ancho por defecto y sin gráficos.
- Sin una hoja que explique los datos.

## Parte A. PDF (ReportLab)

### A1. Fuentes

En `pdf_theme._register_fonts`, registra:

| Fuente | Archivo | Uso |
|--------|---------|-----|
| `Lora` | `Lora-Regular.ttf` | Texto de lectura |
| `Lora-SemiBold` | `Lora-SemiBold.ttf` | Títulos de portada y de sección |
| `Lora-Bold` | `Lora-Bold.ttf` | Cifras grandes de "De un vistazo" |
| `Lora-Italic` | `Lora-Italic.ttf` | Notas al pie |
| `PlexSans` y `PlexSans-SemiBold` | ya existen | Tablas, ejes, etiquetas y cifras pequeñas |

Los TTF de Lora están en esta carpeta (`fuentes-lora/ttf/`) y deben copiarse a `app/static/fonts/ttf/`. Usa `registerFontFamily("Lora", normal=..., bold=..., italic=...)` para que `<b>` e `<i>` funcionen en `Paragraph`. Mantén Helvetica y Times como respaldo si falta un archivo.

### A2. Estructura común de todos los PDF

1. **Portada (media página, no una hoja entera):**
   - banda de 70 mm en `--c-bosque` con las curvas de nivel en blanco al 12 %. Dibújalas con `reportlab.graphics.shapes.Path`, convirtiendo los `d` de `curvas-nivel.svg`, o como imagen PNG pregenerada en `app/static/img/curvas-nivel-pdf.png` a 300 ppp;
   - logotipo blanco, tipo de informe en Lora SemiBold de 26 pt, periodo en Plex de 11 pt y "Datos hasta …" (fecha de la última lectura).
2. **"De un vistazo"** (en la misma primera página, bajo la banda):
   - 3 o 4 cifras grandes (Lora Bold de 28 pt con la etiqueta en Plex de 9 pt);
   - 3 frases de conclusión generadas por `narrative.py`, por ejemplo "Hubo 4 avisos; 1 llegó a Evacuar en la Zona principal." o "El tiempo medio hasta cerrar fue 42 min.";
   - si una cifra no existe, no se pone una frase en la casilla: se omite la casilla.
3. **Secciones** con el título en Lora SemiBold de 14 pt y una regla verde de 1 pt × 24 mm encima (en lugar de texto en color).
4. **Tablas:**
   - Plex de 8,5 pt;
   - cabecera con fondo `--c-bosque-50` y texto `--c-roca`;
   - filas cebra muy suaves (`#F7F9F8`) y cifras alineadas a la derecha;
   - `repeatRows=1`;
   - el nivel como chip de texto con el color del estado (el color solo en el texto y un cuadrito, no en toda la fila).
5. **Pie en cada página:** "Vigía · tipo de informe · periodo", "Página N de M" (usa un `canvasmaker` de dos pasadas), "Generado el … por …" y la frase de herramienta de apoyo.
6. **Márgenes** de 18 mm y retícula de 12 columnas. Imágenes y gráficos al ancho de 12 o 6 columnas, nunca anchos arbitrarios.
7. **Metadatos:** `title`, `author="Vigía"`, `subject`, idioma `es-CO`.

### A3. Gráficos en PDF (ReportLab Graphics)

Mismas reglas que el plan 05 B2:

- conteos enteros: `valueAxis.valueStep` calculado como entero y `labelTextFormat="%d"`;
- colores de serie `--data-*` y colores de estado solo para niveles;
- ejes en gris, sin marco;
- barras con el valor encima;
- con una sola categoría, se muestra una cifra en lugar del gráfico;
- **"Lecturas por gas":** un gráfico de líneas pequeño por gas (pequeños múltiplos, 2 por fila) con la línea del límite, consultando el **rango real de datos**. Usa `data_bounds`, no `now()`.

### A4. Por informe

| Informe | Contenido nuevo |
|---------|-----------------|
| Avisos del periodo | De un vistazo; avisos por día apilados por nivel; avisos por zona (o cifra); tabla de detalle con zona y equipo por nombre; tiempo hasta cerrar |
| Resumen para gerencia | De un vistazo (pendiente de v2); comparación con el periodo anterior (▲▼ con palabra: "3 más que el mes anterior"); zonas con más avisos; lecturas por gas; recomendaciones |
| Confiabilidad | Recall, precisión, F1 y anticipación frente a las metas de la tesis (tabla con "Cumple / No cumple" e icono); matriz de confusión; nota de limitaciones (CH₄ con un episodio) |
| Desempeño de modelo | Ficha del modelo; métricas; curva PR; comparación con persistencia y ETS |
| Turno | Línea de tiempo del turno; avisos; quién los vio y los cerró |
| Asistente (`assistant_pdf.py`) | Misma portada; la pregunta del usuario como cita; la respuesta y las tablas o gráficos; las fuentes del manual |

Elimina el título duplicado: el título del informe sale **solo** en la portada.

### A5. Prueba: `tests/integration/test_informes_archivos.py`

- Genera cada PDF con datos de fábrica y comprueba:
  - empieza con `%PDF`;
  - `pypdf` lee el texto y no contiene "nan", "None" ni "Sin lecturas en el periodo" si hay lecturas;
  - contiene "De un vistazo" (resumen y avisos);
  - la fuente `Lora-SemiBold` está incrustada (`/BaseFont` en los recursos).
- Renderiza la primera página a PNG con `pypdfium2` (agrégalo a `requirements-dev.txt`) y guárdala en `tests/artifacts/` para revisión visual.

## Parte B. Excel (openpyxl)

### B1. Estructura de todos los libros

| Hoja | Contenido |
|------|-----------|
| **Resumen** | Título (Lora no existe en Excel: usa "Georgia" 16 pt negrita en verde bosque), periodo, "Datos hasta", y un bloque de KPI en casillas grandes (cifra de 20 pt y etiqueta de 9 pt) con bordes finos. Debajo, **gráficos nativos de Excel** (`openpyxl.chart`) |
| **Datos** | Tabla de Excel real (`openpyxl.worksheet.table.Table`, estilo `TableStyleMedium7` o uno propio en verde) con filtros, cabecera congelada (`freeze_panes="A2"`), anchos ajustados al contenido (máximo 50) y formatos: fechas `dd/mm/yyyy hh:mm`, cifras `#,##0.00`, porcentajes `0.0%`, conteos `#,##0` |
| **Avisos** | (cuando aplique) tabla con nivel, gas, zona, equipo, valor, límite, creado, visto, cerrado y minutos hasta cerrar. **Formato condicional** en la columna Nivel con el color suave del estado |
| **Cómo leer** | Qué significa cada columna, unidades, de dónde salen los límites, la frase de herramienta de apoyo y la fecha de generación |

Además:

- Nombre de archivo: `vigia_<tipo>_<desde>_<hasta>.xlsx`.
- Propiedades del libro: `title`, `creator="Vigía"`.
- Hoja activa: Resumen. Cuadrícula oculta en Resumen.

### B2. Gráficos nativos

- `BarChart` apilado de avisos por día y nivel, con colores de estado en `graphicalProperties.solidFill`.
- `BarChart` horizontal de zonas con más avisos.
- `LineChart` de la evolución por gas (desde la hoja Datos agrupada por hora o día).
- Ejes con `majorUnit = 1` en conteos, sin líneas de cuadrícula menores y la leyenda abajo.

### B3. Exportación del Tablero

`/api/tablero/exportar.xlsx` produce el mismo libro con los **filtros aplicados**, escritos en la hoja "Cómo leer" ("Zona: Norte; Gas: CO, H₂S; Periodo: …"). Límite de 200.000 filas; si se supera, se avisa en el toast y se sugiere acotar.

### B4. Prueba

En `test_informes_archivos.py`:

- Abre cada xlsx con openpyxl y comprueba:
  - las hojas esperadas;
  - `ws.tables` no vacío en Datos;
  - `freeze_panes`;
  - al menos un gráfico en Resumen (`ws._charts`);
  - formato de fecha en la columna de fecha;
  - ninguna celda con "nan".

## Criterios de aceptación

- [ ] Los PDF abren con portada verde, curvas de nivel, "De un vistazo", Lora en títulos y Plex en tablas.
- [ ] Ningún PDF tiene título duplicado, "nan", seriales en lugar de nombres ni conteos con decimales.
- [ ] Los Excel tienen tabla filtrable, formatos, anchos, gráficos nativos y la hoja "Cómo leer".
- [ ] Las descargas usan el flujo con progreso del plan 03 B3.

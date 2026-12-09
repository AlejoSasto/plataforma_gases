# Plan 01: correcciones urgentes (se ejecuta primero)

> **Para Cursor.** Corrige B1–B14 del diagnóstico en `00_INDICE_Y_DIAGNOSTICO.md`. Cada fallo trae causa, archivo, corrección y prueba. No cambies estilos en este plan: solo lógica, rutas y textos. Al final corre las tres pruebas nuevas.

## B1. Error 500 en `/laboratorio/resultados`

- **Causa:** `app/modules/dashboard/ui_router.py`, función `_lab_resultados_context`, línea ~1085: `"report": report or copy.EMPTY.tabla`. `copy.EMPTY` es un `dict`.
- **Corrección:** `"report": report or copy.EMPTY["tabla"]`. Busca en todo `app/` otros `copy.EMPTY.` en código Python (`grep -rn "copy\.EMPTY\." app --include=*.py`) y cámbialos a acceso por clave. En Jinja `copy.EMPTY.tabla` sí funciona; déjalo.
- **Prueba:** queda cubierta por `test_barrido_rutas.py`.

## B2 y B3. Enlaces de ayuda que dan 404

**Causa:**

- El macro `page_header` (`app/templates/components/macros.html:64`) arma `/ayuda/{{ help_slug }}` con slugs inventados.
- Los slugs reales salen del nombre del archivo en `docs/manual/` (`NN_slug.md`, con `_` convertido en `-`): `que-es-vigia`, `ingresar`, `hoy`, `avisos`, `equipos-historial`, `revisar-un-turno`, `confiabilidad`, `limites`, `informes`, `preguntar`, `equipo-y-roles`, `cargar-datos`, `laboratorio`, `preguntas-frecuentes`.
- Además, `/ayuda/{slug}` devuelve 404 si el rol del usuario no está en `roles:` del frontmatter de esa página, pero el enlace se muestra igual.

**Corrección:**

1. Crea `app/shared/help_links.py`:

   ```python
   """Mapa pantalla → página del manual. Única fuente de slugs de ayuda."""
   from __future__ import annotations

   HELP_SLUG: dict[str, str] = {
       "hoy": "hoy",
       "avisos": "avisos",
       "zonas": "equipos-historial",
       "historial": "equipos-historial",
       "informes": "informes",
       "resumen": "informes",
       "confiabilidad": "confiabilidad",
       "cargar": "cargar-datos",
       "calidad": "cargar-datos",
       "ajustes": "limites",
       "limites": "limites",
       "laboratorio": "laboratorio",
       "equipo": "equipo-y-roles",
       "contactos": "equipo-y-roles",
       "pantallas": "equipo-y-roles",
       "turno": "revisar-un-turno",
       "preguntar": "preguntar",
       "tablero": "hoy",
   }


   def help_url(screen: str, role: str) -> str | None:
       """URL de ayuda si existe y el rol puede verla; si no, None (no se pinta el enlace)."""
       from app.modules.assistant.manual_index import get_index

       slug = HELP_SLUG.get(screen)
       if not slug:
           return None
       for section in get_index().sections:
           if section.slug == slug and (role == "admin" or role in section.roles):
               return f"/ayuda/{slug}"
       return None
   ```

2. Registra `help_url` como global de Jinja en `app/shared/templating.py`. Cambia el macro para recibir la **clave de pantalla** (no el slug) y pintar el enlace solo si `help_url(...)` devuelve algo.
3. En cada `page_header(...)` de las plantillas, pasa la clave de pantalla (`"zonas"`, `"historial"`, etc.).
4. Revisa el frontmatter `roles:` de cada `docs/manual/*.md`. Las páginas de uso general (`hoy`, `avisos`, `equipos-historial`, `informes`, `preguntar`, `preguntas-frecuentes`) deben incluir todos los roles que ven esa pantalla.

**Prueba nueva:** `tests/integration/test_ayuda_slugs.py`.

```python
from app.shared.help_links import HELP_SLUG
from app.modules.assistant.manual_index import get_index


def test_todos_los_slugs_existen():
    reales = {s.slug for s in get_index().sections}
    faltan = {k: v for k, v in HELP_SLUG.items() if v not in reales}
    assert not faltan, f"Slugs de ayuda sin página: {faltan}"


def test_page_header_no_usa_slug_literal():
    from pathlib import Path
    import re
    malos = []
    for p in Path("app/templates").rglob("*.html"):
        for m in re.finditer(r'page_header\([^)]*help_slug\s*=\s*"([^"]+)"', p.read_text(encoding="utf-8")):
            if m.group(1) not in HELP_SLUG:
                malos.append((str(p), m.group(1)))
    assert not malos, malos
```

Además, `test_barrido_rutas.py` (más abajo) visita cada enlace de ayuda visible por rol y exige 200.

## B4. Enlace a `/ajustes/limites` visible para quien no tiene permiso

- **Causa:** algún enlace (tarjeta de aviso o detalle de sensor: "Ver límites") se pinta sin revisar permisos. El menú sí los revisa.
- **Corrección:** crea `can(user, "permiso")` como global de Jinja, usando el mismo chequeo que `navigation._allowed`. Envuelve todo enlace a una ruta protegida con `{% if can(current_user, "thresholds:write") %}` o el permiso que use la ruta. Busca con `grep -rn 'href="/ajustes' app/templates`.
- **Prueba:** `test_barrido_rutas.py` exige que **ningún enlace visible** para un rol devuelva 403.

## B5. Informes: vista previa bloqueada por la CSP (botones muertos)

**Causa:** en `app/templates/reports/index.html`, `hx-vals='js:{…}'` necesita `eval`. La CSP lo bloquea (error de consola: *Evaluating a string as JavaScript violates … 'unsafe-eval'*). Consecuencias:

- La vista previa no carga.
- `#report-pdf` nunca se habilita.
- Los botones de periodo cambian las fechas por JS, pero eso no dispara `change`, así que no se ve nada.

**Corrección:**

1. Mueve el tipo de informe **dentro** del formulario: los radios `name="tipo"` van dentro de `#report-form`. Renombra `start`/`end` a `desde`/`hasta`, o adapta el endpoint.
2. En `#report-preview` deja solo `hx-get="/fragmentos/informes/previa" hx-trigger="load, change from:#report-form, vigia:periodo from:body" hx-include="#report-form"`. **Quita `hx-vals`.**
3. En `app/static/js/pages/reports.js`, al pulsar un botón de periodo:
   - fija las fechas;
   - marca ese botón con `aria-pressed="true"` y `.active`, y desmarca los demás;
   - dispara `htmx.trigger(document.body, "vigia:periodo")`.
4. Cuando el fragmento de vista previa llega con datos (`htmx:afterSwap` sobre `#report-preview`), habilita `#report-pdf` y `#report-xlsx` (este último solo para tipos con Excel). Si llega vacío, deshabilítalos y muestra `copy.REPORTS_UI.preview_empty`.
5. Al cargar la página, preselecciona "30 días" para que la vista previa aparezca con datos de inmediato.

**Prueba:** en `test_botones.py`: en `/informes`, pulsar "7 días" cambia el contenido de `#report-preview`, y después de eso `#report-pdf` no está deshabilitado. Agrega una guardia estática a `tests/guards/test_no_legacy_ui_stack.py`: ninguna plantilla contiene `hx-vals='js:` ni `hx-vals="js:`.

## B6 y B7. Filtros "Todas las zonas" dan 422 (`/avisos`, `/historial`)

- **Causa:** el `<select name="site_id">` tiene `<option value="">Todas</option>`, y FastAPI intenta convertir `""` a `int`.
- **Corrección:** en `app/shared/params.py` (nuevo), crea:

  ```python
  from typing import Annotated, Optional
  from fastapi import Query
  from pydantic import BeforeValidator

  def _blank_to_none(v):
      return None if v in ("", "null", "None") else v

  OptionalInt = Annotated[Optional[int], BeforeValidator(_blank_to_none), Query()]
  ```

  Úsalo en **todos** los parámetros de filtro opcionales de `app/modules/dashboard/ui_router.py` (`site_id`, `sensor_id`, `gas_id`, `hours`, `days`) y de cualquier otro router de UI. Busca con `grep -rn "Optional\[int\] = None" app/modules/*/ui_router.py app/modules/*/router.py`.
- **Prueba:** en `test_barrido_rutas.py`, `GET /avisos?status=abierta&site_id=&origin=` y `GET /historial?site_id=&hours=24` devuelven 200.

## B8. "Actualizar" en Mi cuenta no da señal

- **Corrección:**
  - El formulario de perfil usa `PG.action` con `busy: PG.t("BUSY.saving")`.
  - Al terminar muestra `PG.toast(PG.t("PROFILE.saved"), "ok")`.
  - Si hay error, lo muestra junto al campo.
  - Agrega `PROFILE.saved = "Guardamos tus datos"` a `copy.py`.
- **Prueba:** en `test_botones.py`, pulsar "Actualizar" produce un toast o un mensaje con `role="status"`.

## B9. Zonas llamadas "nan"

**Causa:** al crear `sites`, el ETL convierte a texto un valor vacío de pandas (`str(float("nan")) == "nan"`). La tabla `sites` tiene `name = 'nan'`.

**Corrección:**

1. En el paso del ETL que crea o actualiza sitios (busca `Site(` en `app/modules/ingestion/pipeline/`), normaliza con una función `clean_text(v) -> str | None` que devuelva `None` para `NaN`, `""`, `"nan"`, `"none"` y `"null"` (sin distinguir mayúsculas). Si el nombre queda vacío, usa `copy.SITE_DEFAULT_NAME = "Zona principal"`. Si hay varias sin nombre, usa `"Zona 1"`, `"Zona 2"`, etc.
2. Crea una migración Alembic `xxxx_limpiar_nombres_nan.py` que haga `UPDATE sites SET name = 'Zona principal' WHERE lower(name) IN ('nan','none','null','')`, numerando si hay más de una. Debe tener `downgrade` vacío y documentado.
3. Crea el filtro de Jinja `nombre_zona(site)` que nunca devuelva `nan`. Úsalo en todas las plantillas, el 3D, el PDF y el Excel.
4. **Nombres legibles de equipos:** hoy los sensores se muestran por serial (`2206309128#S0001`). Agrega a la pantalla de zona (admin) la acción "Ponerle nombre" para zona y equipo (campo `display_name` en `instruments`, con migración). En toda la UI muestra `display_name` o, si no hay, "Equipo " + últimos 4 dígitos del serial. El serial completo va en texto secundario con `--font-tech`.

**Prueba:** `tests/integration/test_sin_nan.py` recorre las páginas principales con `client` y exige que ninguna respuesta contenga `>nan<`, ` nan:`, `· nan` ni `nan</`.

## B10. Frescura en minutos crudos y repetida tres veces

**Corrección:**

1. En `app/shared/freshness.py`, crea `humanize_age(minutes) -> str`:
   - `< 60`: "hace N min";
   - `< 1440`: "hace N h";
   - `< 30 días`: "hace N días";
   - más: "desde el 31/03/2023 14:42" (fecha local de la última lectura).
2. Cambia `copy.FRESHNESS["stale"]` a `"Sin datos nuevos {edad}. Lo que ves puede no ser la situación actual."`.
3. **Modo histórico:** si la última lectura tiene más de 7 días, el estado es `historical` (no `stale`).
   - En la barra superior se muestra "Datos hasta 31/03/2023 14:42", con un icono de reloj y color neutro.
   - Hoy y el tablero se calculan **relativos a la última lectura** (ya existe `data_until_label`).
   - Esto es lo correcto para la tesis, porque los datos son históricos.
4. **Una sola aparición:** el mensaje va en la barra superior (corto) y, si `stale`, en una franja bajo la barra superior (largo, con el botón "¿Qué hago?" que abre el modal M6 del plan 03). Se elimina de la tarjeta de estado de Hoy.

**Prueba:** unitaria de `humanize_age` (59 → "hace 59 min", 61 → "hace 1 h", 3000 → "hace 2 días", 600000 → fecha). En `test_sin_nan.py`, ninguna página contiene el patrón `\d{4,} min`.

## B11. Tarjetas de aviso con "—" en Ahora, En 10 min y Límite

- **Corrección:** en `alerts_service.alert_to_dict`:
  - Si el aviso no guardó `value` o `threshold`, completa con la última lectura del sensor y el gas a la hora del aviso, y con el límite vigente en `normative_thresholds`.
  - "En 10 min" sale del pronóstico más cercano. Si no hay pronóstico, la columna **no se muestra** (no "—").
  - Si no hay ninguno de los tres, se oculta la fila de cifras completa.
- En plantilla: la fila de cifras usa el componente `metric-row` (plan 03), que nunca pinta tres guiones.

## B12. Pronóstico plano en 0

- **Causa:** el ciclo de pronóstico rellena huecos con `0.0` (ya señalado en la revisión de software).
- **Corrección:** el gráfico de detalle de aviso pinta solo puntos reales del pronóstico. Si no hay pronóstico, muestra el estado vacío `copy.EMPTY["pronostico"] = "Aún no hay pronóstico para este equipo. Mostramos las últimas lecturas."` y grafica las **últimas 60 lecturas reales** con la línea del límite. En el servicio de pronóstico, no insertar `0.0` como relleno: dejar `NULL` y que el gráfico corte la línea (`connectNulls: false`).

## B13. Resumen para gerencia con cifras apretadas

Se rediseña en el plan 04. Arreglo mínimo aquí:

- Las 4 tarjetas KPI usan `row row-cols-1 row-cols-sm-2 row-cols-xl-4 g-3`.
- El componente `kpi` del plan 03 tiene `min-width: 0` y etiquetas con `text-wrap: balance`.

## B14. Token inexistente

Reemplaza `var(--r-control)` por `var(--r-ctrl)` (en el plan 02 todos los radios pasan a `--r-*` de máximo 4 px).

## Pruebas nuevas de este plan

### `tests/e2e/test_barrido_rutas.py` (pendiente de v2, ampliado)

- Con Playwright (`pytest-playwright`, Chromium local) y `app_is_live()` como `skipif`.
- Para cada uno de los 6 roles, inicia sesión con usuarios creados por `scripts/seed_e2e_users.py` (nuevo: uno por rol, contraseña de `E2E_PASSWORD`). Recorre en anchura todos los `a[href]` y `[hx-get]` internos, con un máximo de 80 por rol, y omite `/salir`, `.pdf`, `.xlsx` y `/api/`.
- Usa `wait_until="domcontentloaded"` más `page.wait_for_timeout(800)`. **No uses `networkidle`**: el `hx-trigger="every Ns"` de Hoy nunca deja la red quieta.
- Por cada página exige:
  - Estado 200. Si hay 302, el destino final es 200.
  - Ningún `pageerror` y ningún `console.error`.
  - Ninguna respuesta ≥ 400 de la propia app.
  - El HTML no contiene `Traceback`, `{{`, `{%`, `[object Object]`, `undefined`, `>nan<` ni `NaN`.
- Además, visita las rutas de la lista `RUTAS_FIJAS`, incluyendo `/avisos?site_id=` y `/historial?site_id=&hours=24`.

### `tests/e2e/test_botones.py` (nuevo)

Para admin, operador y gerencia, en cada página del barrido:

- Lista los botones visibles (`button, a.btn, [role=button]`).
- Omite los destructivos: los que tienen `data-confirm`, o cuyo texto está en `copy.DESTRUCTIVE_WORDS`.
- Recarga la página antes de cada clic, para que cada botón se pruebe desde cero.
- Pulsa cada botón y exige **al menos un efecto**:
  - navegación;
  - una petición de red;
  - un cambio en el DOM (modal abierto, panel desplegado, toast, `aria-expanded` cambiado);
  - una descarga.
- Si no hay efecto, el botón es "muerto" y la prueba falla con la lista de botones muertos.
- Si el clic provoca un error de consola o una respuesta ≥ 400, también falla.

Referencia de la medición (adaptar):

```python
efecto = []
page.on("request", lambda r: efecto.append("red"))
antes = page.evaluate("() => document.body.innerHTML.length + '|' + document.querySelectorAll('.modal.show,.show,[open],.toast.showing,.toast.show').length")
url0 = page.url
page.locator(f"[data-qa-btn='{i}']").click(timeout=3000)
page.wait_for_timeout(900)
despues = page.evaluate("...mismo JS...")
if page.url != url0: efecto.append("nav")
if despues != antes: efecto.append("dom")
assert efecto, f"Botón sin efecto: {texto} en {ruta}"
```

### Criterios de aceptación del plan 01

- [ ] Las 3 pruebas pasan con la app corriendo (`E2E_BASE_URL`).
- [ ] La consola del navegador queda limpia en `/informes`.
- [ ] "Descargar PDF" se habilita sola al abrir Informes.
- [ ] Ninguna pantalla muestra "nan" ni minutos de 4 o más cifras.

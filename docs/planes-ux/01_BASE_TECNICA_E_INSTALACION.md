# Plan 27.1: Base técnica, instalación de Bootstrap y actualización de dependencias

## Objetivo

Dejar instaladas y cargando las librerías del rediseño (Bootstrap 5.3.9, Bootstrap Icons 1.13.2 y Three.js 0.187.0), servidas localmente, con las dependencias del proyecto al día y sin romper las pruebas.

## Estado actual verificado

| Pieza | Hoy | Después |
|---|---|---|
| CSS | Solo CSS propio: `tokens.css`, `base.css`, `components.css`, `layout.css` | Bootstrap 5.3.9 + capa de tema `vigia-bootstrap.css` + CSS propio solo para piezas de Vigía |
| JS de componentes | Ninguno (diálogos y menú hechos a mano en `app.js`) | `bootstrap.bundle.min.js` (incluye Popper) |
| Íconos | Sprite Lucide de 35 íconos (`static/icons/sprite.svg`) | Sprite de Bootstrap Icons (`static/vendor/bootstrap-icons/bootstrap-icons.svg`) |
| 3D | Ninguno | Three.js 0.187.0 (módulo ES), solo en el corte de la mina |
| htmx | 2.0.4 | 2.0.11 (parche, sin cambios incompatibles) |
| ECharts | 5.6.0 (completo, 1 MB) | 5.6.0 se mantiene. ECharts 6 es una versión mayor: solo migrar después del rediseño y con `tests/e2e/test_charts_render.py` en verde |
| Prueba de guardia | `tests/guards/test_no_legacy_ui_stack.py` **prohíbe la palabra «bootstrap»** | Se ajusta (paso 4) |
| CSP | `script-src 'self'`; `style-src 'self' 'unsafe-inline'` (`app/core/csrf.py`) | Se mantiene: todo es local. Agregar `worker-src 'self' blob:` solo si Three.js lo pide |

## Estructura de archivos

```
app/static/vendor/
  bootstrap/5.3.9/css/bootstrap.min.css
  bootstrap/5.3.9/css/bootstrap.min.css.map
  bootstrap/5.3.9/js/bootstrap.bundle.min.js
  bootstrap/5.3.9/js/bootstrap.bundle.min.js.map
  bootstrap-icons/1.13.2/bootstrap-icons.svg      (sprite)
  bootstrap-icons/1.13.2/LICENSE
  three/0.187.0/three.module.min.js
  three/0.187.0/LICENSE
  htmx.min.js                                      (2.0.11)
  echarts.min.js                                   (5.6.0, sin cambios)
  VERSIONS.md                                      (versión, fuente y fecha de cada librería)
app/static/css/
  tokens.css            (fuente única de verdad, plan 02)
  vigia-bootstrap.css   (nuevo: mapea tokens → --bs-*, plan 02)
  components.css        (solo piezas propias de Vigía: estados, franja, mapa, aviso)
  layout.css            (riel, barra superior, rejillas de página)
  motion.css            (nuevo: elevación, microinteracciones y 3D, plan 05)
```

`base.css` desaparece: Bootstrap Reboot ya normaliza. Lo que tenga de propio pasa a `components.css`.

## Pasos

### 0. Primero, los fallos que rompen botones y rutas

Antes de tocar nada visual, ejecuta la **Parte A del plan 08** (fallos F1 a F9 y pruebas del barrido). Orden:

1. Escribe `tests/integration/test_enlaces_validos.py` y comprueba que **falla** por `/equipos/{id}` (F1).
2. Corrige F1, F2, F3, F4 y F5 (son los que hacen que un botón no responda o lleve a una página que no existe). F6 a F9 se cierran con los planes 07 y 08.
3. Crea `tests/guards/test_no_silent_api.py` y `tests/e2e/test_barrido_rutas.py`.
4. Corre `python scripts/verify.py --fast` y las tres pruebas. Commit: `fix(ui): 27.8.A barrido de rutas y botones`.

### 1. Librerías: ya están instaladas, solo verifica

Ya se copiaron a la carpeta del proyecto (no hay que descargar nada):

| Ruta | Contenido |
|---|---|
| `app/static/vendor/bootstrap/5.3.9/css/bootstrap.min.css` (+ `.map`) | Bootstrap 5.3.9 CSS |
| `app/static/vendor/bootstrap/5.3.9/js/bootstrap.bundle.min.js` (+ `.map`) | Bootstrap 5.3.9 JS con Popper, sin jQuery |
| `app/static/vendor/bootstrap-icons/1.13.2/bootstrap-icons.svg` | Sprite de Bootstrap Icons |
| `app/static/vendor/three/0.187.0/three.module.min.js` | Three.js como módulo ES |
| `app/static/vendor/htmx.min.js` | htmx actualizado de 2.0.4 a 2.0.11 |
| `app/static/vendor/VERSIONS.md` | Versiones, licencias y SHA-256 |
| `app/static/fonts/*.woff2`, `app/static/fonts/ttf/IBMPlex*.ttf` | IBM Plex Sans y Sans Condensed (plan 03) |

Comprueba en PowerShell que los hashes coinciden con `VERSIONS.md` (`Get-FileHash -Algorithm SHA256 <archivo>`). Si alguno falta, se descarga con:

```powershell
npm pack bootstrap@5.3.9 bootstrap-icons@1.13.2 three@0.187.0 htmx.org@2.0.11 --pack-destination $env:TEMP
# three 0.187 no trae three.module.min.js: npx esbuild build/three.module.js --bundle --minify --format=esm --outfile=three.module.min.js
```

Después de actualizar htmx, abre Hoy y Avisos y comprueba que los refrescos automáticos siguen funcionando.

### 2. Cargar en `base.html`

Orden de hojas de estilo (el orden importa para que el tema gane sobre Bootstrap):

```html
<link href="/static/vendor/bootstrap/5.3.9/css/bootstrap.min.css" rel="stylesheet">
<link href="/static/css/tokens.css" rel="stylesheet">
<link href="/static/css/vigia-bootstrap.css" rel="stylesheet">
<link href="/static/css/components.css" rel="stylesheet">
<link href="/static/css/layout.css" rel="stylesheet">
<link href="/static/css/motion.css" rel="stylesheet">
```

Scripts al final del `<body>`, todos con `defer` salvo los módulos:

```html
<script src="/static/vendor/htmx.min.js" defer></script>
<script src="/static/vendor/bootstrap/5.3.9/js/bootstrap.bundle.min.js" defer></script>
{% if needs_charts %}<script src="/static/vendor/echarts.min.js" defer></script>
<script src="/static/js/charts.js" defer></script>{% endif %}
<script src="/static/js/app.js" defer></script>
{% if needs_mine3d %}<script type="module" src="/static/js/mine3d.js"></script>{% endif %}
```

- `needs_charts` y `needs_mine3d` los pone cada vista en su contexto (por defecto `False`), así ECharts (1 MB) y Three.js solo se cargan donde se usan.
- Agrega `<html lang="es-CO" data-bs-theme="light">`; la sala usa `data-bs-theme="dark"` además de `data-theme="sala"`.

### 3. Bootstrap y htmx juntos

Bootstrap inicializa tooltips, popovers y menús al cargar. Cuando htmx reemplaza un fragmento, hay que volver a inicializarlos. En `app.js`:

```js
function bootBootstrap(root) {
  root.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => bootstrap.Tooltip.getOrCreateInstance(el));
  root.querySelectorAll('[data-bs-toggle="popover"]').forEach(el => bootstrap.Popover.getOrCreateInstance(el));
}
document.addEventListener("DOMContentLoaded", () => bootBootstrap(document));
document.body.addEventListener("htmx:afterSwap", e => bootBootstrap(e.target));
document.body.addEventListener("htmx:beforeSwap", e => {
  e.target.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => bootstrap.Tooltip.getInstance(el)?.dispose());
});
```

Reemplaza el menú lateral hecho a mano (`setRail` en `app.js`) por un **Offcanvas** de Bootstrap en móvil y tableta, y los `<dialog>` propios por **Modal** de Bootstrap (plan 04).

### 4. Ajustar la prueba de guardia

`tests/guards/test_no_legacy_ui_stack.py` hoy falla con cualquier mención de «bootstrap». Cámbiala para que proteja lo que importa ahora:

- Sigue prohibiendo: `chart.js`, `chart.umd`, `family=Inter`, `theme.css`.
- Prohíbe cualquier URL externa en plantillas y estáticos propios: `https://cdn`, `cdn.jsdelivr`, `unpkg.com`, `cdnjs`, `fonts.googleapis`.
- Prohíbe jQuery (`jquery`).
- Permite `bootstrap` **solo** si apunta a `/static/vendor/bootstrap/`.
- Excluye `app/static/vendor/` del escaneo de textos (son archivos de terceros).

Actualiza el docstring: «F7 v2: Bootstrap 5.3 local con tema Vigía; sin CDN, sin jQuery, sin Chart.js.»

### 5. Actualizar dependencias de Python

Los `requirements*.txt` usan rangos (`>=`). Actualizar dentro de los rangos y fijar lo que quedó instalado:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install --upgrade -r requirements-dev.txt
pip install --upgrade -r requirements-ml.txt     # solo si se usa el Laboratorio
pip freeze > requirements.lock.txt
python scripts/verify.py --fast
```

- **No quitar** los topes que ya existen: `bcrypt<4.1.0` (passlib falla con bcrypt 4.1+), `mlflow<3`, y los de `requirements-ml.txt`. Están ahí por compatibilidad.
- Mover `pytest` y `pytest-asyncio` de `requirements.txt` a `requirements-dev.txt` (lo señala el análisis previo: hoy van a la imagen de producción).
- Si una prueba falla después de actualizar, volver a la versión anterior de ese paquete con un tope (`paquete<versión>`) y anotar el motivo en un comentario.
- Docker: reconstruir con `docker compose build --no-cache app` y probar `http://localhost:8000/ingresar`.

### 6. Limpieza

- Borra `app/static/css/base.css` y las reglas de `components.css` que duplican Bootstrap (`.btn*`, `.card`, `.table`, `.toast`, `.tabs`, `.app-shell`, `.app-sidebar`, `.bottom-nav`, `.btn-ghost`, `.btn-danger`, `.lab-banner`/`.tech-banner` duplicadas). El plan 04 define qué reemplaza a cada una.
- Borra `app/static/icons/sprite.svg` (Lucide) cuando el plan 03 termine la migración de íconos.
- Borra los planes obsoletos de la versión 1 en `docs/planes-ux/` (dicen «OBSOLETO» en la primera línea): `01_PALETA_Y_TOKENS.md`, `02_TIPOGRAFIA.md`, `03_ICONOS_E_IMAGENES.md`, `04_NAVEGACION_Y_ONBOARDING.md`, `05_LENGUAJE_ERRORES_Y_VACIOS.md`, `06_PANTALLAS_CLAVE.md`, `07_REPORTES_VISUALES.md`.

## Criterios de aceptación

- [ ] Las librerías están en `app/static/vendor/` con su versión en la ruta y `VERSIONS.md` actualizado.
- [ ] En DevTools → Network no hay ninguna petición a dominios externos en ninguna pantalla.
- [ ] Hoy y Avisos cargan Bootstrap; ECharts solo se descarga en pantallas con gráficos y Three.js solo en Hoy e Ingresar.
- [ ] La consola del navegador no muestra errores de CSP.
- [ ] `test_no_legacy_ui_stack.py` actualizado pasa y falla si se agrega un enlace a un CDN.
- [ ] `requirements.lock.txt` existe y `python scripts/verify.py --fast` pasa con las dependencias actualizadas.
- [ ] `CLAUDE.md` describe el nuevo stack de frontend.

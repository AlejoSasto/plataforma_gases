# Plan 27.5: Movimiento, profundidad y 3D

> Instrucción para el agente de Cursor: crea `app/static/css/motion.css` y `app/static/js/motion.js` (efectos generales) y `app/static/js/mine3d.js` (escena 3D). Ejecuta las tareas en orden. Prueba cada efecto con «Reducir movimiento» activado en el sistema operativo: todo debe seguir funcionando, solo sin animación.

## Objetivo

Que Vigía se sienta **viva, interactiva y con profundidad**, sin que el movimiento distraiga de lo que importa: la seguridad de las personas en la mina.

## Principios

1. **El movimiento informa.** Cada animación responde a una acción de la persona o anuncia un cambio real (llegó un aviso, cambió el estado, se cargó un dato). No hay animaciones de relleno.
2. **Las alertas mandan.** Si hay un estado Actuar ya o Evacuar en pantalla, se pausan las animaciones decorativas (rotación 3D, inclinación de tarjetas, entradas escalonadas) y solo se mueve el indicador del aviso. Implementación: `document.documentElement.dataset.alert = "on"` cuando el peor estado es actuar o evacuar; en CSS, `[data-alert="on"] .motion-decor { animation: none !important; transition: none !important; }`.
3. **Rápido y suave.** 120 a 240 ms para respuestas, 400 a 600 ms para entradas; curva `--ease: cubic-bezier(.2,.7,.2,1)`. Nada pasa de 800 ms, salvo la rotación lenta de la escena 3D.
4. **Siempre se puede apagar.** `prefers-reduced-motion: reduce` desactiva todo lo decorativo, y la escena 3D queda quieta. Además, un interruptor «Reducir animaciones» en «Mi cuenta» (`localStorage vigia.motion = "reduce"` → `data-motion="reduce"` en `<html>`).
5. **Presupuesto de rendimiento.** Solo se animan `transform` y `opacity`. La escena 3D mantiene ≥ 50 fps en un portátil de gama media y se pausa con la pestaña oculta.

## Tarea 1: Profundidad (sin animación)

- Tres niveles de elevación del plan 02 (`--shadow-1`, `--shadow-2`, `--shadow-float`): paneles en reposo, elementos activos o al pasar el puntero, y flotantes.
- Superficies con un brillo superior de 1 px (`box-shadow: inset 0 1px 0 rgba(255,255,255,.7)`) en tarjetas claras: da sensación de material.
- Fondo de página con un degradado muy sutil de arriba hacia abajo (`linear-gradient(180deg, var(--surface) 0, var(--bg) 320px)`), para que la cabecera respire.
- Barra superior con `backdrop-filter: saturate(140%) blur(10px)` y fondo semitransparente al hacer scroll (clase `.is-scrolled` desde `motion.js`).

## Tarea 2: Microinteracciones (CSS en `motion.css`)

| Elemento | Efecto | Duración |
|---|---|---|
| Botón | Sube 1 px y crece la sombra al pasar el puntero; baja 1 px al presionar | 120 ms |
| Tarjeta interactiva | Sube 2 px, pasa a `--shadow-2` | 180 ms |
| Enlace del menú | Fondo que entra desde la izquierda (`background-size`) | 180 ms |
| Insignia Actuar ya / Evacuar | Halo que pulsa (`box-shadow` animado vía `::after` con `opacity` y `transform: scale`) cada 1,6 s | continuo |
| Cifra (KPI) | Cuenta desde el valor anterior al nuevo cuando cambia (`motion.js`, `requestAnimationFrame`, 500 ms) | 500 ms |
| Toast | Entra desde abajo 12 px con opacidad | 220 ms |
| Modal | Escala de 0,98 a 1 con opacidad | 200 ms |
| Esqueleto de carga | Brillo que recorre (`background-position`) | 1,2 s |

## Tarea 3: Inclinación 3D de tarjetas

Tarjetas de zona (Hoy y Zonas), mosaicos de ícono de los vacíos y tarjetas de tipo de informe reaccionan al puntero con una inclinación ligera, como una placa física.

```css
.tilt { transform-style: preserve-3d; transform: perspective(900px) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)) translateZ(0);
  transition: transform 240ms var(--ease), box-shadow 240ms var(--ease); will-change: transform; }
.tilt:hover { box-shadow: var(--shadow-2); }
.tilt__layer { transform: translateZ(18px); }      /* el ícono o la lectura "flota" sobre la tarjeta */
[data-motion="reduce"] .tilt, [data-alert="on"] .tilt { transform: none !important; }
@media (prefers-reduced-motion: reduce) { .tilt { transform: none !important; } }
```

En `motion.js`: con `pointermove` sobre `.tilt`, calcula `--rx` y `--ry` (máximo ±5°) según la posición relativa; con `pointerleave` vuelve a 0. Solo con puntero fino (`matchMedia("(pointer: fine)")`), nunca en táctil.

## Tarea 4: Transiciones entre pantallas y fragmentos

- htmx 2 soporta la API View Transitions. Activa `htmx.config.globalViewTransitions = true` y usa `view-transition-name` en la franja de estado (`state-banner`) y en el título de página (`page-title`), para que al navegar se transformen en lugar de parpadear.
- Al llegar un fragmento nuevo de Hoy (sondeo), **solo** se anima lo que cambió: compara el `data-version` del elemento y aplica `.flash` (fondo suave que se desvanece en 900 ms) a la fila o tarjeta modificada.
- Entrada escalonada de tarjetas **solo en la primera carga** de Hoy y de Zonas (40 ms entre tarjetas, máximo 8), nunca en refrescos.
- Cambio de estado de la franja: giro 3D de 90° en X (salida) y entrada del nuevo estado (300 ms en total). Si el nuevo estado es Evacuar, sin giro: aparece de inmediato (la seguridad no espera una animación).

## Tarea 5: Corte 3D de la mina (Three.js)

La pieza protagonista. Una vista isométrica en 3D de la mina con sus niveles y las zonas con sensores, coloreadas por estado, que se puede girar un poco y tocar para ir a cada zona.

### Dónde aparece

- **Hoy**: bloque «La mina ahora», 420 px de alto en escritorio, 280 px en tableta. En móvil se reemplaza por la lista de zonas (no se carga Three.js).
- **Ingresar**: versión decorativa sin datos, girando muy lento sobre la foto de bocamina.
- **Sala de control**: a pantalla completa en el tema oscuro, sin interacción.

### Datos

Endpoint nuevo `GET /dashboard/api/mina3d` (en `app/modules/dashboard/api_router.py`), con permiso `status.view`:

```json
{
  "levels": [{"key": "superficie", "name": "Superficie", "depth": 0},
             {"key": "manto1", "name": "Manto 1", "depth": 1},
             {"key": "manto2", "name": "Manto 2", "depth": 2}],
  "zones": [{"id": 3, "name": "Frente 3 Sur", "level": "manto2", "x": 0.82,
             "status": "actuar", "reading": "CH₄ 0,72 %", "href": "/zonas/3"}],
  "galleries": [{"from": 1, "to": 3}],
  "worst": "actuar",
  "updated_at": "2026-12-09T10:35:00-05:00"
}
```

Si el catálogo no tiene nivel ni posición por zona, agrega dos campos opcionales a la zona (`nivel`, `posicion_x`) con una migración de Alembic y un valor por defecto: todas en «Manto 1», repartidas en orden alfabético. Los textos (`name`, `reading`) salen de `copy.py`.

### Escena (`app/static/js/mine3d.js`, módulo ES)

```js
import * as THREE from "/static/vendor/three/0.187.0/three.module.min.js";
```

- **Terreno en capas:** una caja por nivel (`BoxGeometry`), con los colores de la paleta Páramo de más claro (superficie, con una franja verde musgo `#A9BDB3` de vegetación) a más oscuro (mantos, tonos roca `#3F524C` → `#132420`). Material `MeshStandardMaterial` con `roughness: .9`; un corte frontal abierto para ver el interior.
- **Galerías:** tubos (`TubeGeometry`) que unen zonas, en `--surface-2`, con una flecha animada de aire fresco que recorre la galería (textura desplazada) en `--accent`. Se pausa con `data-alert="on"`.
- **Zonas:** un cilindro corto (pin) por zona, color sólido de su estado (`--st-*` leídos con `getComputedStyle`), con un anillo de halo que pulsa si es Actuar ya o Evacuar.
- **Etiquetas:** elementos HTML posicionados sobre la escena (proyectando la posición 3D a la pantalla en cada cuadro), con nombre, ícono de estado y lectura. Así el texto es nítido, accesible y traducible. Son `<a>` con `href` a la zona.
- **Cámara:** ortográfica isométrica. Giro automático muy lento (1 vuelta cada 90 s) entre −20° y +20° (vaivén, no vuelta completa). Arrastrar con el puntero gira dentro de ese rango; rueda del ratón desactivada para no robar el scroll.
- **Foco en alerta:** si hay una zona en Actuar ya o Evacuar, la cámara se detiene, se acerca a esa zona y su etiqueta se agranda. `data-alert="on"`.
- **Luz:** una luz ambiental suave y una direccional desde arriba a la izquierda; sombras desactivadas (rendimiento).
- **Actualización:** consulta el endpoint cada 30 s (o con el mismo sondeo de Hoy) y solo cambia colores y textos; no reconstruye la escena.
- **Rendimiento:** `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))`; detener el bucle con `document.visibilityState === "hidden"` y cuando el bloque sale de la pantalla (`IntersectionObserver`); liberar geometrías con `dispose()` si htmx reemplaza el contenedor.
- **Respaldo:** si no hay WebGL (`!renderer.capabilities` o error al crear el contexto) o `prefers-reduced-motion`, se muestra la lista de zonas agrupada por nivel (la misma del móvil), sin error.

### Accesibilidad de la escena

- El `<canvas>` lleva `aria-hidden="true"`; la información está en las etiquetas HTML y en una lista `.visually-hidden` con todas las zonas, su estado y lectura.
- Las etiquetas se pueden recorrer con Tab y abren la zona con Enter.
- Debajo de la escena, la leyenda de estados (plan 06).

## Tarea 6: Ingresar con profundidad

- Panel izquierdo: foto de bocamina (plan 03) + capa oscura + escena 3D decorativa + lema en `--fs-display`: «Información a tiempo para cuidar a las personas y al entorno.»
- Efecto paralaje con el puntero (máximo 8 px) entre la foto y la escena.
- Formulario a la derecha en una tarjeta con `--shadow-float`.

## Criterios de aceptación

- [ ] Con «Reducir movimiento» activado no se mueve nada decorativo y la escena 3D queda quieta o se reemplaza por la lista.
- [ ] Con un aviso de Evacuar en pantalla, se detienen la rotación, la inclinación y las entradas; solo pulsa el aviso.
- [ ] La escena 3D de Hoy muestra todas las zonas con su estado, y tocar una lleva a `/zonas/{id}` (existe).
- [ ] Lighthouse en Hoy (escritorio): rendimiento ≥ 85. La escena mantiene ≥ 50 fps (DevTools → Performance).
- [ ] Three.js no se descarga en pantallas sin escena ni en móvil.
- [ ] La consola no muestra errores ni avisos de WebGL; sin WebGL se ve la lista sin errores.

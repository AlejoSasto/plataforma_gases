# 36 — Inferencia continua, predicciones guardadas y avisos anticipados

**Objetivo:** que Vigía prediga **todo el tiempo** con un modelo **ya entrenado**, guarde **cada** predicción con su historia, y que los **avisos anticipados salgan de esas predicciones**. El modelo se entrena **una vez** y solo se reentrena cuando hace falta (por calendario o porque empezó a fallar), y nunca reemplaza al anterior si no lo supera.
**Alcance:** modo real y modo aumentado (esquema `aumentado`, Plan 17.9.2). Incluye un **modo reproducción** que hace pasar el histórico 2023–2025 como si llegara en vivo, para ver y medir el sistema completo.
**Numeración:** `27` lo usa el rediseño UX (`docs/planes-ux`, «Páramo») y `28–35` el paquete documental (`documentacion/claude`). Por eso este es el **36**.
**Relación con otros planes:** completa el Plan 25 F5 (reproducción histórica, que hoy es un esqueleto) y reemplaza el ciclo de pronóstico del Plan 17 §9 dentro del proceso web. Ante conflicto sobre inferencia y avisos anticipados, **manda este**. Lo demás del Plan 25 sigue vigente.

---

## 0. Diagnóstico del estado actual (código al commit `01d0c66`)

| Pieza | Dónde | Qué hace hoy | Problema |
|---|---|---|---|
| Ciclo de pronóstico | `app/modules/forecasting/scheduler.py`, `cycle.py::run_cycle` | APScheduler **dentro del proceso web** cada `prediction_job_interval_seconds` (120 s). Apagado por defecto (`prediction_job_enabled=False`) | Con varios workers de uvicorn corre N veces (sin candado). Un único `db.commit()` al final: si falla un sensor, se pierde todo el ciclo. `limit=200` sensores sin orden. Si no hay contexto, inventa una serie con `y = last_value or 0.0` (**relleno con 0,0**). `issued_at = now()` de reloj de pared, no la hora del dato |
| Modelo en producción | `cycle.py::load_production_forecaster` lee `storage/models/production/current.json` | El archivo **no existe**. `model_registry` tiene 0 filas en `production` | Sin modelo, `infer_sensor` solo emite "confirmados". Nunca hubo un pronóstico guardado: `forecasts` = 0 |
| Adaptador ETS de pronóstico | `ml_core/forecasting/adapters/baselines.py::ETSForecaster` | `fit()` **lanza** `ModelUnavailableError` (statsforecast no cableado) | El ETS "de producción" no se puede entrenar |
| ETS de aviso anticipado | `ml_core/early_warning/models.py::fit_holt_params`, `score_ets` | Holt sobre la **cercanía al umbral** (`labels.proximity`), α y β ajustados en entrenamiento, umbral elegido en validación | Solo existe en lote (`pipeline.run_all`). No hay versión incremental "lectura a lectura" ni artefacto guardado |
| Resultados de laboratorio | `lab_model_runs`, `lab_predictions` | Puntajes de validación y prueba por corrida (real y aumentado) | Son evaluación fuera de línea. No sirven como histórico operativo |
| Avisos | `app/modules/alerts/service.py::evaluate_and_create_alert`; `alerts.kind` = anticipado/confirmado; `alerts.origin` = en_vivo/historico | Los confirmados nacen de `has_hard_alarm` (alarma del equipo, STEL o TWA) | No hay avisos anticipados reales. Los 151/1.984 avisos actuales son históricos desde episodios (`scripts/backfill_historical_alerts.py`, marca `closed_by=backfill_eventos`) |
| Cierre de resultados | `cycle.py::close_alert_outcomes` → `alert_outcomes`; vista `missed_events_v` | Acertado/falsa alarma por ventana de 30 min, con minutos de anticipación | Usa `now()` de pared: en reproducción cerraría todo mal. No distingue por versión de modelo |
| Reproducción | `app/modules/forecasting/replay.py` | `replay_alerts()` puro sobre filas de backtest; `main()` solo cuenta filas | No recorre la base, no guarda nada |
| Rejilla de 6 min | `app/modules/ingestion/pipeline/e6_grid.py` | `reindex` exacto sobre la malla | Las lecturas no caen en múltiplos de 6 min: real 19 pasos con valor de 114.111, aumentado 239. `_context_for_sensor` prefiere esa rejilla vacía |
| Variante de datos | `app/core/data_variant.py` | `search_path` por sesión; `VIGIA_BATCH_VARIANT` para procesos por lotes; el modo aumentado nunca notifica | Listo para reutilizar en el worker |
| MLflow | `http://localhost:5000`, experimento `vigia-aviso-anticipado`, backend sqlite + volumen `mlflow_data` | Corridas con tag `dataset_variant` | No se usa el Model Registry. mlflow 2.22.5 soporta alias |

**Métricas de partida** (prueba dic-2025, lecturas reales, `reports/thesis/aviso_anticipado_real_vs_aumentado.md`):

| Modelo | Entrenado con | Precisión | Recall por evento | F1 | Anticipación media |
|---|---|---:|---:|---:|---:|
| ETS Holt (umbral en val.) | real | 0,535 | 0,176 | 0,265 | 5,7 min |
| LSTM | real | 0,228 | 0,471 | 0,307 | 18,4 min |
| XGBoost / RF | real | ≈0,11 | 0,77–0,88 | 0,19 | 22–28 min (avisa en el 86–100 % de las lecturas) |
| cualquiera | aumentado | igual o peor que real | | | |

Ninguno cumple las metas (recall ≥ 0,95, precisión ≥ 0,90, F1 ≥ 0,92). Este plan **no** promete mejorar esas cifras. Promete que el sistema **funcione de forma continua, guardada, medible y reversible**, para que cualquier mejora futura del modelo entre sin rehacer la plataforma.

---

## 1. Principios

1. **Entrenar ≠ predecir.** El worker de inferencia **nunca entrena**. Solo carga un modelo versionado y lo aplica a lecturas nuevas.
2. **Una predicción por lectura nueva, guardada una sola vez.** Clave única. Repetir el ciclo no duplica nada.
3. **Sin relleno.** Si no hay lecturas nuevas, no se predice. Un hueco de más de 30 min corta el tramo (igual que en el entrenamiento, `labels.SEGMENT_GAP_MIN`). Nunca se escribe 0,0 en lugar de un dato.
4. **Sin fuga.** Una predicción en *t* usa solo lecturas ≤ *t* y un modelo con `train_end + embargo < t`. Si no se cumple, se guarda marcada como `dentro_entrenamiento`, se excluye de las métricas y no genera aviso.
5. **La hora es la del dato.** `issued_at` es la hora de la lectura que dispara la predicción (`gas_readings.tiempo_inicio`), no el reloj del servidor. La hora de cálculo va aparte (`computed_at`).
6. **El modelo se cambia solo si mejora**, con registro y vuelta atrás (champion/challenger).
7. **Un solo punto decide la variante** (`app/core/data_variant.py`). El modo aumentado y la reproducción **nunca notifican**.
8. **Lenguaje:** técnico solo en el Laboratorio. En las vistas operativas se dice "lo que viene", "aviso anticipado", "se cumplió / no se cumplió", con textos de `app/shared/copy.py`.

---

## 2. Arquitectura objetivo

```text
            ┌──────────── entrenamiento (a demanda o por disparador) ────────────┐
            │ scripts/train_early_warning.py / retrain_early_warning.py           │
            │   → MLflow run (métricas, dataset_variant, train_end, umbral)       │
            │   → Model Registry: vigia-aviso-{real|aumentado}  vN                │
            │   → alias «candidato»  ──(promoción con reglas §7)──► «produccion»  │
            └──────────────────────────────────────────────────────────────────────┘
                                                │ (carga por alias, caché local)
ETL inbox ─► gas_readings ─► worker de inferencia (proceso aparte, 1 por variante)
                              │ cursor por sensor-gas (marca de agua)
                              │ estado Holt incremental por tramo
                              ├─► early_warning_predictions   (cada predicción)
                              ├─► alerts kind=anticipado      (si supera el umbral)
                              ├─► alerts kind=confirmado      (si la lectura cruza)
                              └─► inference_runs              (bitácora del ciclo)
                                                │
cierre de resultados (mismo worker, hora del dato) ─► alert_outcomes, missed_events_v
                                                │
monitor de salud (diario) ─► model_health ─► disparador de reentrenamiento
```

---

## F0 — Higiene previa

**Objetivo:** quitar las piezas que harían fallar el resto.

1. **Sacar el pronóstico del proceso web.** En `app/main.py` deja de llamarse `start_forecast_scheduler()`. Si `prediction_job_enabled=True`, el arranque falla con un mensaje que diga que la inferencia corre en el worker. `scheduler.py` y `cycle.py::run_cycle` pasan a `legacy/` cuando F3 esté en verde.
2. **Corregir la rejilla de 6 min** (`e6_grid.py`). En vez de `reindex` exacto, agrupa por `ts.floor("6min")` y toma el último valor del paso. Luego sigue con `ffill(limit=max_impute_steps)` como hoy. Regenera `reading_grid` en real (`scripts/rebuild_grid.py`) y en aumentado (`build_augmented_mode.py --skip-etl`).
3. **`_context_for_sensor`** deja de preferir una rejilla vacía. El worker de F3 no la usa: trabaja sobre lecturas.
4. **Ajustes nuevos** en `app/core/config.py`: `inference_interval_seconds=360`, `inference_batch_readings=5000`, `inference_max_lag_minutes=30`, `notify_anticipated_levels=["actuar","evacuar"]`.

**Archivos:** `app/main.py`, `app/core/config.py`, `app/modules/ingestion/pipeline/e6_grid.py`, `scripts/rebuild_grid.py`.
**Aceptación:** la app arranca sin scheduler de pronóstico. Con el flag viejo en `true` no arranca y dice por qué. La rejilla real tiene más de 10.000 pasos con valor.
**Pruebas:**
- `tests/unit/test_e6_grid_floor.py`: lecturas a :03 y :59 caen en su paso; los huecos de más de 3 pasos quedan `is_missing`.
- `tests/integration/test_no_web_scheduler.py`.

---

## F1 — Modelo de aviso entrenado una vez y versionado

**Objetivo:** un artefacto de modelo que el worker pueda cargar sin reentrenar, con el umbral de decisión y la descripción del dataset incluidos.

1. **Puntuador incremental** `ml_core/early_warning/serving.py`:
   - `class HoltState(level, trend, segment_id, last_ts, dt_median, n)`.
   - `class EarlyWarningScorer`, con:
     - `from_params(alpha, beta, threshold, horizons_min, gap_min)`;
     - `step(state, ts, value, gas) -> (state, prox_now, score)`. Aplica la misma matemática que `score_ets`, pero una lectura a la vez;
     - `level_for(score, gas)`: qué nivel del Decreto cruzaría (vigilar/actuar/evacuar), usando `labels.specs_for`.
   - **Prueba de paridad:** sobre el split de prueba, `step` lectura a lectura da los mismos puntajes que `score_ets` en lote (tolerancia 1e-9). Es la garantía de que lo medido en el Laboratorio es lo que corre en vivo.
2. **Empaquetado MLflow** (`mlflow.pyfunc.PythonModel`, en `ml_core/early_warning/mlflow_model.py`). Artefactos:
   - `params.json`: α, β, umbral, horizontes, `gap_min`, nombre del modelo;
   - `dataset.json`: variante, `train_end`, `val_end`, filas reales y sintéticas usadas o excluidas (lo de `train_lab_variants.data_summary`), hash SHA-256 de las lecturas de entrenamiento;
   - `metrics.json`: validación y prueba por evento, y por gas;
   - `signature`: entrada (sensor, gas, ts, valor) → salida (score, alerta, nivel).
3. **Registro:** `scripts/register_early_warning_model.py --variant real|aumentado --model ets [--from-run <run_id>]`.
   - Crea la versión en `vigia-aviso-real` o `vigia-aviso-aumentado` con alias `candidato`.
   - Escribe una fila en `model_registry` (`algorithm`, `version`, `mlflow_run_id`, `artifact_uri`, `status='staging'`, `scope` = variante).
   - **Primera vez:** promueve directo a `produccion`, porque no hay campeón. Esa promoción queda auditada en `audit_log`.
4. **Caché local:** el worker descarga el artefacto a `storage/models/{variant}/{model}/{version}/` para seguir funcionando si MLflow se cae. Si MLflow no responde, usa la última versión en caché y lo deja escrito en `inference_runs.errors`. Nunca usa otro modelo con el mismo nombre (regla 3 del Plan 25).
5. **Candidatos:** XGBoost, RF y LSTM se registran con el mismo contrato (`step` con ventana de rasgos y secuencia de 12). La LSTM exige TensorFlow en la imagen del worker (ver decisión D1).

**Archivos:** nuevos `ml_core/early_warning/serving.py`, `ml_core/early_warning/mlflow_model.py`, `scripts/register_early_warning_model.py`. Se modifica `scripts/train_early_warning.py` para que devuelva α, β y umbral reutilizables.
**Aceptación:**
- `vigia-aviso-real` v1 con alias `produccion` en MLflow, con su fila en `model_registry`. Lo mismo para aumentado.
- El artefacto se carga sin red, desde la caché.
**Pruebas:**
- `tests/unit/test_early_warning_serving.py`: paridad con el lote, reinicio de tramo tras un hueco y nivel por gas (O2 por debajo).
- `tests/unit/test_register_model.py`: con MLflow local en `file:` temporal, registra, pone el alias y lo carga de vuelta.

---

## F2 — Tablas de predicciones y bitácora (migración Alembic)

Migración `migrations/versions/xxxx_inferencia_continua.py`. Crea las tablas en `public` y las copia en `aumentado`: se agregan a `AUG_TABLES` en `data_variant.py` y `build_aug_schema` las replica.

1. **`early_warning_predictions`**, una fila por predicción:

| Columna | Tipo | Nota |
|---|---|---|
| id | bigserial | |
| sensor_id | int FK | |
| gas_code | varchar(10) | |
| reading_id | int FK `gas_readings` | lectura que la disparó |
| issued_at | timestamptz | hora del dato |
| target_from / target_to | timestamptz | `issued_at + 5` / `+ 10` min (ventana del aviso) |
| horizons_min | int[] | {6, 12} |
| value_now, prox_now | numeric | valor y cercanía al límite en *t* |
| score | numeric | cercanía esperada (máx. sobre horizontes) |
| threshold | numeric | umbral de la versión |
| above_threshold | bool | |
| expected_level | varchar(16) | vigilar/actuar/evacuar o null |
| model_name, model_version | varchar | |
| model_registry_id | int FK | |
| run_mode | varchar(16) | `en_vivo` \| `reproduccion` |
| inference_run_id | int FK | |
| in_training_window | bool | principio 4 |
| computed_at | timestamptz default now() | |
| **UNIQUE** | (sensor_id, issued_at, model_registry_id, run_mode) | idempotencia |

   Índices: `(sensor_id, issued_at desc)`, `(above_threshold, issued_at)`.

2. **`inference_cursors`**, la marca de agua y el estado por serie: `(sensor_id PK, model_registry_id, run_mode, last_reading_ts, last_reading_id, holt_level, holt_trend, segment_id, dt_median, updated_at)`. Al cambiar de versión de modelo el estado se recalcula desde el inicio del tramo actual (warm-up), sin saltarse lecturas.
3. **`inference_runs`**, la bitácora: `(id, variant, run_mode, model_registry_id, started_at, finished_at, sim_clock_from, sim_clock_to, readings_read, predictions_written, alerts_opened, alerts_closed, errors jsonb, status)`.
4. **`alerts`**: columnas nuevas `prediction_id` FK (null para confirmados), `episode_key` (sensor + nivel + inicio del tramo, para deduplicar) e `inference_run_id`.
5. **`alert_outcomes`**: columnas nuevas `model_registry_id` y `run_mode`, para las métricas por versión.
6. **`model_health`** (F6): se crea aquí para no tener dos migraciones.

**Aceptación:** `alembic upgrade head` y `downgrade -1` limpios en la base de pruebas. Las tablas existen en los dos esquemas. La guardia `test_no_synthetic_in_training` sigue en verde.
**Pruebas:** se amplía `tests/integration/test_data_variant.py` (las tablas nuevas existen en `aumentado`, y escribir en modo aumentado no toca `public`). Se agrega `tests/integration/test_migration_inferencia.py`.

---

## F3 — Worker de inferencia separado del proceso web

**Archivo principal:** `app/workers/inference.py` (`python -m app.workers.inference --variant real|aumentado [--once] [--replay ...]`).

1. **Arranque**
   - Fija la variante con `VIGIA_BATCH_VARIANT`, como `build_augmented_mode.py`.
   - Toma `pg_try_advisory_lock(hashtext('vigia-inferencia-' || variant))`. Si no lo consigue, termina con "ya hay un worker corriendo". Esto evita la doble ejecución.
   - Carga el modelo por alias `produccion` (caché, F1.4).
2. **Ciclo** (cada `inference_interval_seconds`, 6 min por defecto):
   1. Consulta la versión del alias. Si cambió, recarga el modelo y marca los cursores para warm-up. Esto no reentrena: solo vuelve a leer el artefacto.
   2. Abre `inference_runs` con `status='running'`.
   3. Por cada sensor-gas activo con lecturas nuevas (`tiempo_inicio > last_reading_ts`), lee como máximo `inference_batch_readings` en orden.
   4. Avanza el estado Holt lectura a lectura y genera una predicción por lectura.
   5. Escribe en lote con `INSERT ... ON CONFLICT DO NOTHING`.
   6. Aplica las reglas de avisos de F4.
   7. Actualiza el cursor. Hace un **commit por sensor-gas**: un fallo en un sensor no tumba los demás.
   8. Cierra los resultados vencidos (F4.4) con la **hora del dato**: `max(issued_at)` del ciclo, no `now()`.
   9. Cierra `inference_runs` con conteos y errores (`status='ok'|'parcial'|'error'`).
3. **Errores:** hasta 3 reintentos con espera creciente por errores de conexión. Las excepciones por sensor van a `errors` con el sensor y el mensaje. Tres ciclos seguidos en `error` dejan un registro en `audit_log`.
4. **Despliegue:**
   - Servicio `inference-real` en `docker-compose.yml` (misma imagen que la app, `command: python -m app.workers.inference --variant real`, `restart: unless-stopped`).
   - `inference-aumentado` queda **opcional** (perfil `aumentado` de compose).
   - Fuera de Docker se arranca a mano. Lo documenta `documentacion/claude/34_MANUAL_DEL_PROGRAMADOR.md`.
5. **Lecturas nuevas en vivo:** llegan por el ETL de la bandeja (`sensors_ingestion/scheduler.py`). El worker no lee archivos, solo `gas_readings`.

**Archivos:** nuevos `app/workers/__init__.py`, `app/workers/inference.py`, `app/modules/forecasting/inference_service.py` (lógica pura, comprobable sin bucle). Se modifica `docker-compose.yml`.
**Aceptación:**
- Con el worker corriendo y un archivo nuevo en la bandeja, en menos de 2 ciclos aparecen predicciones de esas lecturas.
- Dos workers de la misma variante: el segundo sale.
- `--once` dos veces seguidas no escribe nada la segunda vez.
- Ninguna predicción con valor inventado.
**Pruebas:**
- `tests/integration/test_inference_worker.py` cubre:
  - idempotencia;
  - candado;
  - hueco de 30 min que reinicia el tramo;
  - sin lecturas nuevas = 0 predicciones;
  - un fallo en un sensor no impide los demás;
  - variante aumentada que no toca `public`.
- `tests/unit/test_inference_service.py`.

---

## F4 — Avisos anticipados que salen de las predicciones

1. **Apertura** (`app/modules/alerts/anticipated.py`):
   - Si `above_threshold` y `in_training_window = false`, y no hay un aviso anticipado abierto con el mismo `episode_key`, se crea `Alert` con estos campos:
     - `kind='anticipado'`, `level=expected_level`, `prediction_id`;
     - `expected_at = target_from`;
     - `message` y `plain_message` con la plantilla de `copy.py`, por ejemplo "Lo que viene: H2S podría llegar a *Actuar ya* entre las 10:05 y las 10:10";
     - `recommendation` de `recommendation_for_gas`.
   - El tipo se distingue **sin color**, con etiqueta e ícono de `copy.ALERT_KIND`, como ya pidió Alejo en 27.9.1.
2. **Histéresis y deduplicación:**
   - Un solo aviso anticipado por episodio. Se considera el mismo episodio mientras el puntaje no baje de `0,9 × umbral` durante 2 lecturas seguidas o no pasen 30 min sin lecturas.
   - Si el nivel esperado sube (actuar → evacuar), se **actualiza** el aviso abierto y se registra el cambio. No se abre otro.
3. **Confirmados por lectura:**
   - Cuando la lectura misma cruza el límite del Decreto (`labels.event_flags` incremental), se crea o actualiza un aviso `kind='confirmado'`.
   - Si había un anticipado abierto del mismo episodio, se enlaza y queda como "se cumplió".
   - Esto reemplaza la dependencia actual de `has_hard_alarm` (alarma del equipo, STEL o TWA), que se mantiene como segunda fuente.
4. **Cierre de resultados:** `close_alert_outcomes(db, as_of=<hora del dato>)` revisa cada anticipado:
   - si hay un `threshold_event` que empieza en `[issued_at, target_to + tolerancia]`, queda `acertado`, con los minutos de anticipación;
   - si no lo hay, queda `falsa_alarma`;
   - los episodios sin anticipado previo ya aparecen en `missed_events_v` (no avisado).
   Se guardan `model_registry_id` y `run_mode`.
5. **Episodios en vivo:** el worker detecta los cruces de forma incremental y crea `threshold_events` (`detected_by='worker'`), para no depender de `rebuild_events.py` en lote.
6. **Notificaciones:**
   - Modo real y `run_mode='en_vivo'`: `dispatch_alert_notifications` solo para los niveles de `notify_anticipated_levels` (los confirmados siguen con su política actual).
   - Modo aumentado o reproducción: **nunca**. Ya está garantizado por `is_augmented()` y se agrega `run_mode`.
   - Los avisos de reproducción llevan `origin='historico'`, quedan `resuelta` al cerrar el episodio (guardia `historic_presented_as_open`) y registran "habría notificado a…" sin enviar (Plan 25 F5.2).

**Archivos:** nuevo `app/modules/alerts/anticipated.py`. Se modifican `app/modules/alerts/service.py`, `app/modules/forecasting/cycle.py::close_alert_outcomes` (pasa a `app/modules/alerts/outcomes.py` con `as_of`), `app/modules/stakeholders/service.py` y `app/shared/copy.py`.
**Aceptación:**
- Al reproducir diciembre de 2025 en real salen avisos anticipados enlazados a su predicción, sin duplicados por episodio.
- Cada aviso cerrado tiene su resultado.
- En modo aumentado y en reproducción, `alert_notifications` queda en 0.
**Pruebas:**
- `tests/unit/test_anticipated_rules.py`: apertura, histéresis, subida de nivel y cierre.
- `tests/integration/test_anticipated_outcomes.py`: acertado con anticipación, falsa alarma, no avisado.
- `tests/integration/test_no_notify_replay_aug.py`.

---

## F5 — Modo reproducción (el histórico "como si llegara en vivo")

**Uso:**
```text
python -m app.workers.inference --variant real --replay --from 2025-10-01 --to 2025-12-31 --speed 60
python -m app.workers.inference --variant aumentado --replay --from 2024-01-01 --to 2025-12-31 --speed max
```

1. **Reloj simulado:** `sim_now` arranca en `--from` y avanza `speed × tiempo real`. `--speed max` procesa sin esperar, para medir.
   - El worker trata como "nuevas" solo las lecturas con `tiempo_inicio ≤ sim_now`. Las lecturas ya están en la base: la reproducción **no inserta lecturas** y no toca `gas_readings`.
2. **Dónde escribe (propuesta, ver D4):**
   - En el **mismo esquema** de la variante, con `run_mode='reproduccion'` y `inference_run_id`.
   - Los avisos se crean con `origin='historico'`.
   - Las pantallas operativas muestran por defecto solo `en_vivo`. El Laboratorio y el filtro "Origen" muestran la reproducción.
   - Se borra por corrida: `python -m app.workers.inference --delete-replay <run_id>`.
   - Así las tablas reales **no se contaminan**: todo queda marcado, se puede filtrar y borrar.
3. **Cursores propios:** cada reproducción usa cursores con `run_mode='reproduccion'` y no mueve los de en vivo.
4. **Sin fuga:**
   - Si `--from` es anterior a `train_end + embargo` del modelo, la corrida se niega, salvo con `--allow-in-sample`.
   - Con ese permiso, las predicciones quedan `in_training_window=true` y no cuentan en las métricas.
5. **Relación con los avisos históricos actuales** (`backfill_eventos`): son solo confirmados por episodio. Se conservan o se borran según la decisión D5.
6. **Panel en el Laboratorio** (solo admin): variante, rango, velocidad, iniciar o detener, y progreso a partir de `inference_runs`.

**Archivos:** se modifica `app/workers/inference.py` (opciones de reproducción). Hay una ruta nueva `POST /laboratorio/reproduccion` en `app/modules/dashboard/ui_router.py`, auditada, que lanza el proceso en segundo plano. Plantilla nueva `app/templates/laboratorio/reproduccion.html`. Se reemplaza `app/modules/forecasting/replay.py` (queda como fachada).
**Aceptación:**
- Reproducir oct–dic 2025 en real con `--speed max` termina con predicciones para todas las lecturas del rango, avisos anticipados con resultado y métricas por evento iguales (±1 episodio) a las de `train_lab_variants` para el mismo modelo y umbral. Esta es la prueba de que el sistema en vivo y el laboratorio dicen lo mismo.
- Repetirla no duplica nada.
- Borrarla deja las tablas como estaban.
**Pruebas:** `tests/integration/test_replay.py` cubre idempotencia, borrado por corrida, negativa por fuga y paridad de métricas en un mini dataset.

---

## F6 — Monitoreo y reentrenamiento (solo cuando haga falta)

1. **Salud del modelo** (`app/workers/model_monitor.py`, una vez al día o al final de cada reproducción). Por variante, versión y `run_mode`, sobre una ventana móvil de 30 días **de datos**:
   - precisión, recall por evento, F1, anticipación media y mediana, % de lecturas con aviso;
   - número de episodios;
   - deriva: PSI de la distribución de `prox_now` y de `dt` entre lecturas contra la referencia del entrenamiento (guardada en `dataset.json`).
   El resultado se guarda en `model_health`.
2. **Disparadores de reentrenamiento** (todos configurables):
   - recall por evento < 0,5 × el de validación durante 2 ventanas;
   - PSI > 0,2;
   - % de lecturas con aviso > 2 × el de validación;
   - calendario (mensual) **solo si hay lecturas nuevas** desde el último `train_end`.
   Con los datos actuales, que son estáticos, **no se dispara nada**: el reentrenamiento queda a demanda.
3. **Reentrenamiento** (`scripts/retrain_early_warning.py --variant`):
   - ventana creciente;
   - `train_end` = último mes cerrado menos 2 meses; validación = los 2 meses siguientes;
   - misma tubería de `ml_core/early_warning` (sin fuga, exclusión de copias en aumentado);
   - registra la versión nueva con alias `candidato`.
4. **Promoción champion/challenger** (`scripts/promote_early_warning_model.py`, también un botón en el Laboratorio con auditoría). El candidato pasa a `produccion` solo si, **en la misma validación temporal**:
   - F1 por evento ≥ F1 del campeón + 0,02;
   - recall por evento no peor;
   - anticipación media ≥ 5 min;
   - % de avisos no mayor que 1,5 × el del campeón.
   Si no cumple, queda `candidato` con el informe de por qué.
5. **Vuelta atrás:** `promote --rollback` mueve el alias a la versión anterior. El worker la detecta en el siguiente ciclo (F3.2.1). Las predicciones guardan su versión, así que el histórico no se mezcla.

**Archivos:** nuevos `app/workers/model_monitor.py`, `scripts/retrain_early_warning.py`, `scripts/promote_early_warning_model.py` y `ml_core/early_warning/drift.py`.
**Aceptación:**
- `model_health` se llena después de una reproducción.
- Un candidato peor no se promueve y el informe dice por qué.
- El rollback cambia la versión usada en el siguiente ciclo.
**Pruebas:** `tests/unit/test_promotion_rules.py`, `tests/unit/test_drift_psi.py`, `tests/integration/test_rollback_alias.py` (MLflow `file:` temporal).

---

## F7 — Pantallas

**Operación** (lenguaje natural, `copy.py`):
1. **Avisos:** filtro "Tipo" (anticipado o confirmado) y filtro "Origen" (en vivo o reproducción e histórico). El detalle de un anticipado muestra:
   - "Lo que veíamos venir": hora, nivel esperado y ventana;
   - "Qué pasó": se cumplió a los N minutos, no se cumplió, o pendiente;
   - "Qué hacer".
2. **Inicio / Estado:** el bloque "Lo que viene" usa la última predicción guardada por equipo y gas. Si tiene más de `inference_max_lag_minutes` dice "Sin datos recientes", nunca un valor viejo como si fuera actual.
3. **Revisar un turno** (Plan 25): incluye los anticipados de la reproducción con su resultado.

**Laboratorio** (técnico):
4. **Predicciones guardadas** (`/laboratorio/predicciones`):
   - por equipo y gas, gráfico ECharts de la cercanía real contra el puntaje y el umbral, con los avisos y episodios marcados;
   - tabla paginada de `early_warning_predictions` con versión de modelo y `run_mode`.
5. **Salud del modelo** (`/laboratorio/salud`): serie de `model_health` por versión, disparadores activos, campeón y candidato, y botones de promover y volver atrás (solo admin).
6. **Reproducción** (`/laboratorio/reproduccion`): F5.6.
7. Todas las pantallas funcionan en los dos modos y muestran la banda en aumentado (Plan 17.9.2).

**Archivos:** plantillas nuevas en `app/templates/laboratorio/`, rutas en `ui_router.py`, y en `copy.py` los bloques `LAB_PREDICCIONES`, `LAB_SALUD`, `LAB_REPRODUCCION` y `ALERT_OUTCOME_TEXT`. CSS solo con tokens de `tokens.css`.
**Aceptación:** las pruebas de render pasan en los dos modos. La guardia de textos literales y la de términos prohibidos en operación siguen en verde.
**Pruebas:** se amplía `tests/integration/test_data_variant.py::MAIN_PAGES` y se agrega `tests/ui/test_anticipated_detail.py`.

---

## F8 — Orden, comandos y cierre

| Fase | Depende de | Duración estimada | Resultado visible |
|---|---|---|---|
| F0 | — | 0,5 día | Web sin scheduler, rejilla útil |
| F1 | F0 | 1,5 días | Modelo v1 en MLflow con alias `produccion` (real y aumentado) |
| F2 | F1 | 0,5 día | Tablas en los dos esquemas |
| F3 | F2 | 2 días | Worker guardando predicciones de forma continua |
| F4 | F3 | 2 días | Avisos anticipados con resultado |
| F5 | F4 | 1,5 días | Reproducción 2023–2025 en real y aumentado |
| F6 | F5 | 1,5 días | Salud del modelo, champion/challenger, rollback |
| F7 | F4–F6 | 2 días | Pantallas |

**Comando de demostración al cierre:**
```text
python scripts/register_early_warning_model.py --variant real --model ets
python scripts/register_early_warning_model.py --variant aumentado --model ets
python -m app.workers.inference --variant real --replay --from 2025-10-01 --to 2025-12-31 --speed max
python -m app.workers.inference --variant aumentado --replay --from 2025-10-01 --to 2025-12-31 --speed max
python -m app.workers.model_monitor --variant real
python -m app.workers.model_monitor --variant aumentado
python scripts/verify.py --fast
```

**Definición de terminado del Plan 36:**
- [ ] F0: sin pronóstico en el proceso web; rejilla corregida.
- [ ] F1: puntuador incremental con paridad exacta al lote; versión en el Model Registry con alias; caché local.
- [ ] F2: migración en los dos esquemas, reversible.
- [ ] F3: worker con candado, cursor, commit por serie, sin relleno, idempotente.
- [ ] F4: anticipados desde predicciones, con histéresis, enlace al cruce real y resultados; sin notificaciones en aumentado ni en reproducción.
- [ ] F5: reproducción con paridad de métricas contra el Laboratorio; borrado por corrida.
- [ ] F6: `model_health`, disparadores, promoción con reglas y rollback.
- [ ] F7: pantallas en los dos modos; textos en `copy.py`.
- [ ] `verify.py --fast` y las pruebas nuevas en verde; bitácora actualizada.

---

## 9. Riesgos

1. **Falsas alarmas y episodios sin aviso.** Con el campeón ETS de hoy (P 0,535, R 0,176 en prueba), cerca de la mitad de los anticipados no se cumplen y más de 8 de cada 10 episodios llegan sin aviso previo.
   - Mitigación: los **confirmados por lectura siguen siendo la defensa principal**; los anticipados se presentan como "posibilidad", con su acierto histórico visible; solo se notifican los niveles de `notify_anticipated_levels`.
   - Este plan da la infraestructura para medir y mejorar, no la mejora.
2. **XGBoost y RF avisan casi siempre** (86–100 % de las lecturas). Promoverlos inundaría la pantalla. Las reglas de F6.4 lo impiden: tope de % de avisos.
3. **Datos de detectores portátiles, irregulares y con huecos.** El "en vivo" depende de que lleguen archivos a la bandeja. Sin datos nuevos, el sistema solo se ve funcionar en reproducción.
4. **LSTM en el worker:** TensorFlow pesa más de 500 MB y en Windows tiene el problema de orden de importación. Aislarlo en una imagen aparte si se elige (D1).
5. **MLflow con sqlite:** sirve para una máquina. Con despliegue (Plan 09) pasa a PostgreSQL. La caché local cubre las caídas.
6. **Modo aumentado:** las copias de meses reales no aportan información nueva (Plan 17.9.2). Su modelo es para comparar, no para operar.

---

## 10. Decisiones abiertas para Alejo

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| D1 | Modelo inicial en `produccion` | ETS (liviano, P 0,535, R 0,18) / LSTM (F1 0,307, R 0,47, pesado) | **ETS** como campeón inicial; LSTM como candidato para la primera prueba champion/challenger |
| D2 | Un campeón por variante o uno solo | `vigia-aviso-real` y `vigia-aviso-aumentado` separados / uno compartido | **Separados**, para comparar sin mezclar |
| D3 | Qué anticipados se notifican en vivo | ninguno / actuar y evacuar / todos | **Actuar y evacuar**; vigilar solo en pantalla |
| D4 | Dónde escribe la reproducción del modo real | mismo esquema con `run_mode` y borrado por corrida / esquema aparte `reproduccion` | **Mismo esquema, marcado**: más simple y filtrable; el esquema aparte duplica tablas otra vez |
| D5 | Avisos históricos de `backfill_eventos` | conservar junto a la reproducción / borrarlos cuando la reproducción esté lista | **Borrarlos** al cerrar F5: la reproducción produce anticipados y confirmados con su resultado |
| D6 | Frecuencia del worker | cada 6 min (ciclo) / por evento (al terminar cada carga del ETL) | **6 min**, más un disparo inmediato al terminar el ETL de la bandeja |
| D7 | Calendario de reentrenamiento | mensual con datos nuevos / solo por disparador / solo manual | **Por disparador + mensual si hay datos nuevos**; con los datos actuales, manual |
| D8 | ¿Correr el worker aumentado siempre? | servicio fijo / solo bajo demanda | **Bajo demanda** (perfil de compose), para no gastar recursos |

---

## Prompt para Cursor

```text
Eres el agente de implementación de Vigía. Ejecuta planes/36_INFERENCIA_CONTINUA_Y_AVISOS_ANTICIPADOS.md
fase por fase (F0 → F7), en bucle:
1. Implementa el siguiente paso.
2. Corre las pruebas de la fase y python scripts/verify.py --fast.
3. Si falla: causa raíz, corrige, repite (máx. 5 intentos; si no, detente y escribe en la bitácora qué bloquea).
4. Registra en planes/BITACORA_BUCLE.md: paso, archivos, resultado, decisiones.
5. Al cerrar cada fase, revisa su criterio de aceptación punto por punto.
Contexto: CONTEXTO_SISTEMA.md, planes 17, 25 y este (manda este en inferencia y avisos anticipados).
Reglas: el worker nunca entrena; sin relleno con 0.0; sin fuga (train_end + embargo < issued_at);
hora del dato, no del reloj; un solo punto de variante (app/core/data_variant.py); modo aumentado y
reproducción nunca notifican; nunca Base.metadata.create_all (solo Alembic); textos en copy.py;
CSS solo con tokens; no borrar corridas de mlruns. Usa las decisiones D1–D8 que Alejo haya fijado.
Prohibido desactivar o saltar pruebas para pasar.
```

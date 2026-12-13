# 36 — Inferencia continua, predicciones guardadas y avisos anticipados (todos los modelos, modo sombra)

**Objetivo:** que Vigía prediga **todo el tiempo** con **todos** los modelos **ya entrenados** (persistencia, ETS, XGBoost, Random Forest y LSTM), guarde **cada** predicción de cada modelo con su historia, y que los **avisos anticipados salgan de esas predicciones**.
- **Uno solo** (alias `produccion`) genera los avisos que ve el operador y que se notifican.
- Los demás corren **en sombra**: predicen, se guardan y se miden contra lo que pasó, pero sus "avisos sombra" solo los ve el analista o el admin y nunca se notifican.
- Cada modelo se entrena **una vez** y solo se reentrena cuando hace falta.
- Un modelo en sombra pasa a producción con un clic **solo si supera** al actual con reglas fijas, y se puede volver atrás.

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

1. **Entrenar ≠ predecir.** El worker de inferencia **nunca entrena**. Solo carga modelos versionados y los aplica a lecturas nuevas.
2. **Una predicción por lectura nueva y por modelo, guardada una sola vez.** Clave única. Repetir el ciclo no duplica nada.
3. **Sin relleno.** Si no hay lecturas nuevas, no se predice. Un hueco de más de 30 min corta el tramo (igual que en el entrenamiento, `labels.SEGMENT_GAP_MIN`). Nunca se escribe 0,0 en lugar de un dato.
4. **Sin fuga.** Una predicción en *t* usa solo lecturas ≤ *t* y un modelo con `train_end + embargo < t`. Si no se cumple, se guarda marcada `in_training_window`, se excluye de las métricas y no genera aviso.
5. **La hora es la del dato.** `issued_at` es la hora de la lectura que dispara la predicción (`gas_readings.tiempo_inicio`), no el reloj del servidor. La hora de cálculo va aparte (`computed_at`).
6. **Todos predicen, uno decide.** Todos los modelos disponibles predicen en cada ciclo. Solo el que tiene alias `produccion` crea avisos para operación y notificaciones. Los de sombra nunca notifican ni aparecen en las vistas operativas.
7. **Fallos aislados por modelo.** Si un modelo falla o no está instalado, se registra y los demás siguen. Nunca se sustituye por otro con su nombre (regla 3 del Plan 25).
8. **El de producción se cambia solo si otro lo supera** con reglas fijas, mínimo de episodios y sin bajar el recall, con registro y vuelta atrás.
9. **Un solo punto decide la variante** (`app/core/data_variant.py`). El modo aumentado y la reproducción **nunca notifican**.
10. **Lenguaje:** técnico solo en el Laboratorio. En las vistas operativas se dice "lo que viene", "aviso anticipado", "se cumplió / no se cumplió", con textos de `app/shared/copy.py`.

---

## 2. Arquitectura objetivo

```text
        ┌──────────── entrenamiento (una vez; luego a demanda o por disparador) ────────────┐
        │ scripts/train_early_warning.py / retrain_early_warning.py                           │
        │   → una corrida MLflow por modelo (métricas, dataset_variant, train_end, umbral)    │
        │   → Model Registry: vigia-aviso-{variante}-{modelo}  vN                             │
        │       alias «produccion» (uno solo por variante) · alias «sombra» (los demás)       │
        └───────────────────────────────────────────────────────────────────────────────────────┘
                                         │ carga por alias, caché local
ETL inbox ─► gas_readings ─► worker de inferencia (1 por variante; LSTM en worker propio)
                              │ cursor por sensor-gas y modelo
                              ├─► early_warning_predictions  (todas, con modelo+versión+rol)
                              ├─► alerts audience=operacion  (solo el modelo «produccion»)
                              ├─► alerts audience=sombra     (los demás; solo analista/admin)
                              ├─► alerts kind=confirmado     (si la lectura cruza; uno por episodio)
                              └─► inference_runs / inference_run_models (bitácora por modelo)
                                         │
cierre de resultados (hora del dato) ─► alert_outcomes por aviso, también los sombra
                                         │
monitor de salud (diario) ─► model_health por modelo ─► propuesta de promoción / reentrenamiento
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

## F1 — Todos los modelos entrenados una vez y versionados

**Objetivo:** un artefacto por modelo que el worker pueda cargar sin reentrenar, con el umbral de decisión y la descripción del dataset. Los cinco modelos comparten el mismo contrato.

1. **Contrato común** en `ml_core/early_warning/serving.py`:
   - `class SeriesState`: estado por sensor-gas (tramo, última hora, mediana de `dt`, ventana de rasgos, últimas 12 lecturas para la LSTM, estado Holt).
   - `class EarlyWarningScorer(Protocol)`, con:
     - `name`, `version`, `threshold`;
     - `warmup(state, readings)`;
     - `step(state, ts, value, gas) -> (state, prox_now, score)`;
     - `level_for(score, gas)`.
   - Implementaciones, una por modelo, que reutilizan el código de `ml_core/early_warning/models.py` y `features.py`:

| Modelo | Clase | Qué guarda el artefacto | Cálculo por lectura |
|---|---|---|---|
| Persistencia | `PersistenceScorer` | umbral | `prox_now` (no aprende nada; es la línea base) |
| ETS Holt | `HoltScorer` | α, β, umbral, horizontes | Holt incremental sobre la cercanía |
| XGBoost | `TabularScorer("xgboost")` | `model.json` de xgboost, lista de rasgos, umbral | rasgos causales de `features.build_features` en la ventana del tramo → `predict_proba` |
| Random Forest | `TabularScorer("random_forest")` | `model.joblib`, rasgos, umbral | ídem |
| LSTM | `SequenceScorer` | `model.keras`, `TrainOnlyScaler` (media y desviación del entrenamiento), umbral | secuencia de 12 → `predict` |

2. **Paridad lote = en vivo (obligatoria para los cinco):** sobre el split de prueba, `step` lectura a lectura da los mismos puntajes que `pipeline.run_all` en lote (tolerancia 1e-9 para persistencia y ETS, 1e-6 para árboles y LSTM). Si un modelo no pasa la paridad, no se registra.
3. **Empaquetado MLflow** (`mlflow.pyfunc.PythonModel` en `ml_core/early_warning/mlflow_model.py`, con un `loader_module` por tipo):
   - `params.json` (hiperparámetros y umbral);
   - `dataset.json`: variante, `train_end`, `val_end`, filas reales y sintéticas usadas o excluidas (lo de `train_lab_variants.data_summary`), hash SHA-256 de las lecturas de entrenamiento y la distribución de referencia de `prox_now` y `dt` para la deriva de F6;
   - `metrics.json`: validación y prueba por evento y por gas;
   - `requirements`: la LSTM declara `tensorflow`; los demás, no.
4. **Registro:** `scripts/register_early_warning_models.py --variant real|aumentado [--models all|ets,xgboost,...] [--from-batch <batch>]`.
   - Registra una versión por modelo en `vigia-aviso-{variante}-{modelo}`.
   - Le pone alias `sombra` y escribe su fila en `model_registry` (`status='shadow'`, `scope` = variante).
   - **Primera vez:** el modelo elegido en D1 recibe el alias `produccion` (`status='production'`), con auditoría.
   - **Invariante:** un solo `produccion` por variante. Lo garantiza un índice único parcial en `model_registry (scope) WHERE status='production'`.
5. **Caché local:** `storage/models/{variante}/{modelo}/{version}/`. Si MLflow no responde, el worker usa la caché y lo anota en la bitácora.
6. **Entorno de la LSTM:**
   - El `.venv` de la app no tiene TensorFlow y no se agrega; la imagen de la app queda liviana.
   - La LSTM corre en un **worker aparte** con imagen propia: `docker/Dockerfile.worker-tf`, Python 3.11 + `tensorflow-cpu`, con TensorFlow importado antes que pandas.
   - Si ese worker no está corriendo, la LSTM queda **"no disponible"** en la bitácora y en el Laboratorio. Los otros cuatro siguen. Nunca hay un respaldo con su nombre.
   - Fuera de Docker, la LSTM corre con el Python del sistema, que sí tiene TensorFlow (como hoy `train_lab_variants.py`).

**Archivos:** nuevos `ml_core/early_warning/serving.py`, `ml_core/early_warning/mlflow_model.py`, `scripts/register_early_warning_models.py` y `docker/Dockerfile.worker-tf`. Se modifican `scripts/train_early_warning.py` y `ml_core/early_warning/pipeline.py` para que devuelvan los objetos entrenados (hoy solo devuelven métricas).
**Aceptación:**
- En MLflow hay 5 modelos registrados por variante: uno con `produccion` y los demás con `sombra`, cada uno con su fila en `model_registry`.
- Paridad en verde para los cinco.
- Sin TensorFlow, el registro de la LSTM se reporta como "no disponible" y los otros cuatro se registran igual.
**Pruebas:**
- `tests/unit/test_early_warning_serving.py`: paridad por modelo, reinicio de tramo tras un hueco y nivel por gas (O2 por debajo).
- `tests/unit/test_register_models.py`: MLflow `file:` temporal, alias únicos y carga desde la caché.
- La prueba de la LSTM se marca `slow` y se salta con motivo si no hay TensorFlow.

---

## F2 — Tablas de predicciones y bitácora (migración Alembic)

Migración `migrations/versions/xxxx_inferencia_continua.py`. Crea las tablas en `public` y las copia en `aumentado`: se agregan a `AUG_TABLES` en `data_variant.py` y `build_aug_schema` las replica.

1. **`early_warning_predictions`**, una fila por lectura y por modelo:

| Columna | Tipo | Nota |
|---|---|---|
| id | bigserial | |
| sensor_id, gas_code | int FK, varchar(10) | |
| reading_id | int FK `gas_readings` | lectura que la disparó |
| issued_at | timestamptz | hora del dato |
| target_from / target_to | timestamptz | `issued_at + 5` / `+ 10` min |
| value_now, prox_now | numeric | |
| score, threshold, above_threshold | numeric, numeric, bool | |
| expected_level | varchar(16) | vigilar/actuar/evacuar o null |
| model_name, model_version, model_registry_id | varchar, varchar, int FK | |
| role | varchar(12) | `produccion` \| `sombra` **en el momento de predecir** (no cambia si después se promueve) |
| run_mode | varchar(16) | `en_vivo` \| `reproduccion` |
| inference_run_id | int FK | |
| in_training_window | bool | |
| computed_at | timestamptz | |
| **UNIQUE** | (sensor_id, issued_at, model_registry_id, run_mode) | idempotencia |

   Índices: `(model_registry_id, issued_at)`, `(sensor_id, issued_at desc)`, `(above_threshold, role, issued_at)`.
   **Volumen esperado:** real ≈ 13.900 lecturas × 5 modelos ≈ 70.000 filas por reproducción completa; aumentado ≈ 150.000 × 5 ≈ 750.000. Se puede particionar por mes si pasa de 5 millones (decisión D9).
2. **`inference_cursors`**: `(sensor_id, model_registry_id, run_mode)` PK, `last_reading_ts`, `last_reading_id`, `state jsonb` (estado del modelo para esa serie), `updated_at`. **Un cursor por modelo**, así un modelo caído se pone al día después sin frenar a los demás.
3. **`inference_runs`**, uno por ciclo: `(id, variant, run_mode, started_at, finished_at, sim_clock_from, sim_clock_to, readings_read, status)`.
   **`inference_run_models`**, uno por ciclo y modelo: `(run_id, model_registry_id, role, predictions_written, alerts_opened, duration_ms, status ok|error|no_disponible, error text)`.
4. **`alerts`**: columnas nuevas:
   - `prediction_id` FK (null para confirmados);
   - `model_registry_id`;
   - `audience` varchar(12): `operacion` | `sombra`, con check (`sombra` ⇒ `kind='anticipado'`);
   - `episode_key`;
   - `inference_run_id`.
   **Todas** las consultas operativas filtran `audience='operacion'`. Se cambia `alerts/service.py::list_alerts`, que por defecto excluye `sombra`, y se agrega una guardia (prueba) que recorre los servicios operativos.
5. **`alert_outcomes`**: columnas nuevas `model_registry_id`, `role` y `run_mode`.
6. **`model_health`** (F6): `(variant, model_registry_id, role, window_end, window_days, n_episodes, precision, recall_event, f1_event, lead_mean, lead_median, alert_rate, psi_prox, psi_dt, triggers jsonb)`.
7. **`model_promotions`**: `(id, variant, from_registry_id, to_registry_id, decided_by, decided_at, kind promote|rollback, evidence jsonb)`.

**Aceptación:**
- `alembic upgrade head` y `downgrade -1` limpios en la base de pruebas.
- Las tablas existen en los dos esquemas.
- El índice único de `produccion` impide tener dos.
- La guardia `test_no_synthetic_in_training` sigue en verde.
**Pruebas:**
- Se amplía `tests/integration/test_data_variant.py`.
- Nuevas: `tests/integration/test_migration_inferencia.py` y `tests/guards/test_shadow_not_operational.py` (ningún servicio operativo devuelve avisos `sombra`).

---

## F3 — Worker de inferencia separado del proceso web (todos los modelos)

**Archivo principal:** `app/workers/inference.py`.
```text
python -m app.workers.inference --variant real|aumentado [--models all|sin-lstm|lstm] [--once] [--replay ...]
```

1. **Arranque**
   - Fija la variante con `VIGIA_BATCH_VARIANT`.
   - Toma un candado de PostgreSQL por variante y grupo de modelos: `pg_try_advisory_lock(hashtext('vigia-inferencia-' || variante || '-' || grupo))`. Así el worker principal (`sin-lstm`) y el worker TF (`lstm`) conviven, y dos del mismo grupo no.
   - Carga los modelos de su grupo por alias (`produccion` y `sombra`), desde la caché.
2. **Ciclo** (cada `inference_interval_seconds`, 6 min por defecto):
   1. Revisa las versiones y los alias. Si cambiaron, recarga **solo** ese modelo y lo pone en warm-up. No reentrena.
   2. Lee **una vez** las lecturas nuevas por sensor-gas (desde el cursor más atrasado del grupo) y las reparte a cada modelo según su cursor.
   3. Por cada modelo, dentro de su `try`, con tiempo límite por modelo (`inference_model_timeout_seconds`, 120 por defecto):
      - avanza los estados y escribe predicciones con `INSERT ... ON CONFLICT DO NOTHING`;
      - aplica las reglas de avisos de F4 según su rol;
      - actualiza su cursor y hace `commit`.
      Un error o un tiempo agotado deja `inference_run_models.status='error'` y **no** toca a los demás.
   4. Cierra los resultados vencidos (F4.4) con la hora del dato.
   5. Cierra `inference_runs`.
3. **Costo por ciclo** (meta medida en F3, no supuesta), con el volumen en vivo de un detector portátil (decenas de lecturas por ciclo):
   - persistencia y ETS: < 1 s;
   - XGBoost y RF: < 5 s (rasgos más `predict_proba` en lote por sensor);
   - LSTM en CPU: < 30 s.
   Para la reproducción completa con `--speed max`, la meta es: real < 10 min y aumentado < 60 min con los cinco modelos. Si no se cumple, se procesa en lotes por modelo y el resultado se anota en la bitácora.
4. **Despliegue:**
   - `inference-real` (imagen de la app, `--models sin-lstm`) e `inference-real-tf` (imagen `worker-tf`, `--models lstm`) en `docker-compose.yml` con `restart: unless-stopped`.
   - Los de aumentado van en el perfil `aumentado` (D8).
   - El worker TF es **opcional**: si no se levanta, la LSTM figura como no disponible.
5. **Lecturas nuevas en vivo:** llegan por el ETL de la bandeja (`sensors_ingestion/scheduler.py`). El worker no lee archivos.

**Archivos:** nuevos `app/workers/__init__.py`, `app/workers/inference.py` y `app/modules/forecasting/inference_service.py` (lógica pura). Se modifica `docker-compose.yml`.
**Aceptación:**
- Con los workers corriendo y un archivo nuevo en la bandeja, en menos de 2 ciclos hay predicciones de **los cinco** modelos (cuatro sin el worker TF).
- Dos workers del mismo grupo: el segundo sale.
- `--once` repetido no escribe nada.
- Un modelo forzado a fallar no frena a los demás.
- Ninguna predicción con valor inventado.
**Pruebas:**
- `tests/integration/test_inference_worker.py` cubre:
  - idempotencia;
  - candado por grupo;
  - hueco de 30 min;
  - sin lecturas nuevas = 0;
  - modelo que lanza excepción → los otros escriben;
  - modelo no disponible → `no_disponible`;
  - la variante aumentada no toca `public`.
- `tests/unit/test_inference_service.py`.

---

## F4 — Avisos anticipados (producción) y avisos sombra

1. **Apertura** (`app/modules/alerts/anticipated.py`), por modelo:
   - Si `above_threshold`, `in_training_window = false`, y no hay un anticipado abierto del mismo `episode_key` y **del mismo modelo**, se crea un `Alert` con estos campos:
     - `kind='anticipado'`, `level=expected_level`, `prediction_id`, `model_registry_id`;
     - `expected_at=target_from`;
     - `audience='operacion'` si el rol de la predicción es `produccion`, `audience='sombra'` si es `sombra`;
     - mensaje de `copy.py`, por ejemplo "Lo que viene: H2S podría llegar a *Actuar ya* entre las 10:05 y las 10:10";
     - `recommendation` de `recommendation_for_gas`.
   - El tipo se distingue **sin color**: etiqueta e ícono de `copy.ALERT_KIND`, como en 27.9.1.
2. **Histéresis y deduplicación** (igual para todos los modelos, para compararlos en igualdad):
   - Un aviso por episodio y modelo. Es el mismo episodio mientras el puntaje no baje de `0,9 × umbral` durante 2 lecturas seguidas o no pasen 30 min sin lecturas.
   - Si el nivel esperado sube, se actualiza el aviso abierto; no se abre otro.
3. **Confirmados por lectura** (no dependen de ningún modelo):
   - Cuando la lectura cruza el límite del Decreto (`labels.event_flags` incremental), se crea un `kind='confirmado'`, `audience='operacion'`, uno por episodio.
   - Se enlaza con el anticipado de producción del mismo episodio, si lo había.
   - `has_hard_alarm` queda como segunda fuente.
   - El worker crea los `threshold_events` en vivo (`detected_by='worker'`).
4. **Cierre de resultados** (`app/modules/alerts/outcomes.py::close_alert_outcomes(db, as_of=<hora del dato>)`) para **todos** los anticipados, de producción y sombra:
   - `acertado` si un `threshold_event` empieza en `[issued_at, target_to + tolerancia]`, con los minutos de anticipación;
   - si no, `falsa_alarma`.
   - Se guardan `model_registry_id`, `role` y `run_mode`.
   - Los episodios sin aviso previo **de un modelo dado** se calculan por modelo en una vista nueva, `missed_events_by_model_v`. Tiene la misma lógica que `missed_events_v`, pero cruza también por `model_registry_id`.
5. **Notificaciones:**
   - Solo `audience='operacion'`, modo real y `run_mode='en_vivo'`, con los niveles de `notify_anticipated_levels` (D3).
   - **Nunca**: avisos sombra, modo aumentado o reproducción. Se refuerza en `stakeholders/service.py::dispatch_alert_notifications`, que devuelve 0 si `audience != 'operacion'`, y queda cubierto por prueba.
   - En reproducción se registra "habría notificado a…" sin enviar (Plan 25 F5.2).
6. **Visibilidad de la sombra:** solo los roles con `models.train` (analista y admin) ven avisos sombra, y solo en el Laboratorio. El operador nunca los ve: no aparecen en Avisos, Inicio, Turno, Informes ni en el asistente.

**Archivos:** nuevos `app/modules/alerts/anticipated.py`, `app/modules/alerts/outcomes.py` y la vista en la migración de F2. Se modifican `app/modules/alerts/service.py`, `app/modules/stakeholders/service.py`, `app/modules/forecasting/cycle.py` (sale `close_alert_outcomes`), `app/modules/assistant/tools/avisos.py` (filtra `operacion`) y `app/shared/copy.py`.
**Aceptación:**
- Al reproducir diciembre de 2025 en real, cada uno de los cinco modelos tiene sus avisos con su resultado.
- El operador ve solo los de producción.
- `alert_notifications` = 0 en sombra, aumentado y reproducción.
**Pruebas:**
- `tests/unit/test_anticipated_rules.py`: apertura por rol, histéresis, subida de nivel.
- `tests/integration/test_anticipated_outcomes.py`: acertado, falsa alarma y no avisado por modelo.
- `tests/integration/test_shadow_visibility.py`: el operador no ve sombra en ninguna pantalla ni API; el analista sí, en el Laboratorio.
- `tests/integration/test_no_notify_shadow_replay_aug.py`.

---

## F5 — Modo reproducción (el histórico "como si llegara en vivo")

**Uso:**
```text
python -m app.workers.inference --variant real --replay --from 2025-10-01 --to 2025-12-31 --speed 60
python -m app.workers.inference --variant aumentado --replay --from 2024-01-01 --to 2025-12-31 --speed max
```

1. **Reloj simulado:** `sim_now` arranca en `--from` y avanza `speed × tiempo real`; `--speed max` no espera.
   - Solo se tratan como nuevas las lecturas con `tiempo_inicio ≤ sim_now`.
   - La reproducción **no inserta lecturas**.
   - Corren **todos los modelos** disponibles, con sus roles del momento.
2. **Dónde escribe (propuesta, D4):**
   - En el **mismo esquema** de la variante, con `run_mode='reproduccion'` e `inference_run_id`.
   - Los avisos llevan `origin='historico'` y se resuelven al cerrar el episodio.
   - Las pantallas operativas muestran por defecto solo `en_vivo`.
   - Se borra por corrida: `python -m app.workers.inference --delete-replay <run_id>`.
3. **Cursores propios** (`run_mode='reproduccion'`): no mueven los de en vivo.
4. **Sin fuga:** se niega si `--from` es anterior a `train_end + embargo` de **algún** modelo, salvo `--allow-in-sample`. Con ese permiso, las predicciones afectadas quedan `in_training_window=true` y no cuentan.
5. **Avisos históricos actuales** (`backfill_eventos`): ver D5.
6. **Panel en el Laboratorio** (solo admin): variante, rango, velocidad, modelos, iniciar o detener, y progreso por modelo a partir de `inference_run_models`.

**Archivos:** se modifica `app/workers/inference.py`. Hay una ruta nueva `POST /laboratorio/reproduccion` (auditada) y una plantilla `laboratorio/reproduccion.html`. `forecasting/replay.py` queda como fachada.
**Aceptación:**
- La reproducción de oct–dic 2025 en real con `--speed max` termina con predicciones y avisos con resultado para cada modelo.
- Las métricas por evento de cada modelo coinciden (±1 episodio) con las de `train_lab_variants` para el mismo modelo, umbral y periodo de prueba. Es la prueba de que en vivo y Laboratorio dicen lo mismo.
- Repetirla no duplica.
- Borrarla deja las tablas como estaban.
**Pruebas:** `tests/integration/test_replay.py` cubre idempotencia, borrado, negativa por fuga y paridad de métricas por modelo en un mini dataset.

---

## F6 — Comparación en vivo, promoción con un clic y reentrenamiento

1. **Salud por modelo** (`app/workers/model_monitor.py`, una vez al día y al final de cada reproducción):
   - **Ventana:** por variante, `run_mode` y modelo, sobre una ventana móvil de 30 días **de datos**. Los cinco modelos se calculan sobre los **mismos** episodios, así la comparación es justa.
   - **Métricas:** precisión, recall por evento, F1, anticipación media y mediana, % de lecturas con aviso y número de episodios.
   - **Deriva:** PSI de `prox_now` y `dt` contra la referencia del entrenamiento.
   - El resultado se guarda en `model_health`.
2. **Propuesta de promoción.** Un modelo en sombra queda **propuesto** si, en la misma ventana y con los mismos episodios, cumple **todas** estas reglas (configurables en `app_settings`, con estos valores de partida):
   - mínimo **20 episodios** en la ventana, y al menos 2 ventanas seguidas cumpliendo;
   - F1 por evento ≥ F1 de producción + **0,02**;
   - recall por evento **nunca menor** que el de producción;
   - anticipación media ≥ 5 min;
   - % de lecturas con aviso ≤ **1,5 ×** el de producción y ≤ 30 % en absoluto. Esto deja fuera a XGBoost y RF tal como están hoy (86–100 %);
   - sin estado `error` en más del 5 % de sus ciclos.
   Las propuestas se ven en el Laboratorio con la evidencia: tabla lado a lado y episodios que uno acertó y el otro no.
3. **Promoción con un clic** (analista o admin, `models.train`, con confirmación):
   - `POST /laboratorio/modelos/{id}/promover` mueve el alias `produccion` al modelo propuesto, y el anterior pasa a `sombra`, todo en una transacción. Se registra en `model_promotions` y `audit_log`.
   - El worker lo detecta en el siguiente ciclo.
   - Las predicciones pasadas conservan el rol que tenían (`role` se fija al predecir).
   - **Promover sin propuesta** exige que un admin escriba un motivo. Queda marcado `forzada` en la auditoría.
4. **Vuelta atrás:** `POST /laboratorio/modelos/rollback` devuelve `produccion` al modelo anterior según `model_promotions`.
5. **Reentrenamiento** (`scripts/retrain_early_warning.py --variant --models`), por disparador:
   - recall < 0,5 × validación durante 2 ventanas;
   - PSI > 0,2;
   - % de avisos > 2 × validación;
   - mensual si hay lecturas nuevas desde el último `train_end`.
   Con ventana creciente y la tubería de `ml_core/early_warning` (sin fuga, exclusión de copias en aumentado). La nueva versión entra como `sombra` y compite como cualquier otra. Con los datos de hoy, que son estáticos, es manual.

**Archivos:** nuevos `app/workers/model_monitor.py`, `ml_core/early_warning/drift.py`, `ml_core/early_warning/promotion.py` (reglas puras), `scripts/retrain_early_warning.py` y `scripts/promote_early_warning_model.py` (equivalente de línea de comandos). Rutas en `ui_router.py`.
**Aceptación:**
- `model_health` tiene los cinco modelos después de una reproducción.
- Un sombra peor no queda propuesto y la pantalla dice qué regla no cumplió.
- La promoción y la vuelta atrás cambian el modelo que avisa en el siguiente ciclo, sin tocar el histórico.
- Un operador recibe 403 en esas rutas.
**Pruebas:**
- `tests/unit/test_promotion_rules.py`: cada regla por separado, mínimo de episodios, recall que no baja.
- `tests/unit/test_drift_psi.py`.
- `tests/integration/test_promote_rollback.py`: MLflow `file:` temporal, índice único, auditoría y 403 para operador.

---

## F7 — Pantallas

**Operación** (lenguaje natural, `copy.py`). Solo usan `audience='operacion'`:
1. **Avisos:** filtro "Tipo" (anticipado o confirmado) y filtro "Origen". El detalle de un anticipado muestra:
   - "Lo que veíamos venir": hora, nivel esperado y ventana;
   - "Qué pasó": se cumplió a los N minutos, no se cumplió, o pendiente;
   - "Qué hacer".
2. **Inicio / Estado:** "Lo que viene" usa la última predicción **del modelo de producción** por equipo y gas. Si tiene más de `inference_max_lag_minutes` dice "Sin datos recientes".
3. **Revisar un turno:** incluye los anticipados de producción de la reproducción con su resultado.

**Laboratorio** (técnico; analista y admin):
4. **Comparación en vivo** (`/laboratorio/modelos-en-vivo`):
   - tabla de los cinco modelos con rol, versión, estado del último ciclo (ok / error / no disponible), precisión, recall, F1, anticipación, % de avisos y episodios, en la ventana elegida;
   - columna "frente a producción" con la diferencia;
   - propuesta de promoción con sus reglas cumplidas o no, y botones Promover y Volver atrás con confirmación.
   - Selector de modo real/aumentado (Plan 17.9.2) y de `run_mode`.
5. **Predicciones guardadas** (`/laboratorio/predicciones`):
   - por equipo y gas, gráfico ECharts de la cercanía real contra el puntaje de cada modelo (series que se pueden prender y apagar) y su umbral;
   - avisos de producción y sombra marcados con forma distinta, no solo con color;
   - episodios reales sombreados;
   - tabla paginada de `early_warning_predictions`.
6. **Avisos sombra** (`/laboratorio/avisos-sombra`): lista filtrable por modelo, con su resultado.
7. **Reproducción** (`/laboratorio/reproduccion`): F5.6.
8. Todas funcionan en los dos modos, con la banda en aumentado.

**Archivos:** plantillas nuevas en `app/templates/laboratorio/`, rutas en `ui_router.py`, y en `copy.py` los bloques `LAB_MODELOS_EN_VIVO`, `LAB_PREDICCIONES`, `LAB_AVISOS_SOMBRA`, `LAB_REPRODUCCION` y `ALERT_OUTCOME_TEXT`. CSS solo con tokens.
**Aceptación:**
- Render en los dos modos.
- Las guardias de textos literales y términos prohibidos siguen en verde.
- Un operador no puede abrir las páginas del Laboratorio ni ver avisos sombra.
**Pruebas:** se amplía `tests/integration/test_data_variant.py::MAIN_PAGES`. Nuevas: `tests/ui/test_anticipated_detail.py` y `tests/ui/test_lab_live_models.py`.

---

## F8 — Orden, comandos y cierre

| Fase | Depende de | Duración estimada | Resultado visible |
|---|---|---|---|
| F0 | — | 0,5 día | Web sin scheduler, rejilla útil |
| F1 | F0 | 3,5 días | 5 modelos por variante en MLflow con paridad; worker TF aparte |
| F2 | F1 | 1 día | Tablas en los dos esquemas, índice único de producción |
| F3 | F2 | 3 días | Worker con todos los modelos, fallos aislados, costo medido |
| F4 | F3 | 2,5 días | Avisos de producción y sombra con resultado |
| F5 | F4 | 1,5 días | Reproducción con paridad por modelo |
| F6 | F5 | 2,5 días | Comparación en vivo, promoción con un clic, rollback |
| F7 | F4–F6 | 3 días | Pantallas |
| **Total** | | **≈ 17,5 días** | (el plan solo con ETS era ≈ 11) |

**Comando de demostración al cierre:**
```text
python scripts/register_early_warning_models.py --variant real --models all
python scripts/register_early_warning_models.py --variant aumentado --models all
docker compose up -d inference-real inference-real-tf
python -m app.workers.inference --variant real --replay --from 2025-10-01 --to 2025-12-31 --speed max --models all
python -m app.workers.inference --variant aumentado --replay --from 2025-10-01 --to 2025-12-31 --speed max --models all
python -m app.workers.model_monitor --variant real
python -m app.workers.model_monitor --variant aumentado
python scripts/verify.py --fast
```

**Definición de terminado del Plan 36:**
- [ ] F0: sin pronóstico en el proceso web; rejilla corregida.
- [ ] F1: cinco modelos con contrato común, paridad exacta al lote, registrados con alias (uno en `produccion` por variante); LSTM en worker propio u "no disponible".
- [ ] F2: migración en los dos esquemas, reversible; la sombra no se filtra a operación (guardia).
- [ ] F3: worker con candado por grupo, cursor por modelo, commit por modelo, sin relleno, idempotente; costo por ciclo medido.
- [ ] F4: avisos de producción y sombra con histéresis y resultado; solo producción notifica; sin notificaciones en sombra, aumentado ni reproducción.
- [ ] F5: reproducción con paridad de métricas por modelo contra el Laboratorio; borrado por corrida.
- [ ] F6: `model_health` por modelo, propuesta con reglas, promoción con un clic, rollback y auditoría.
- [ ] F7: pantallas en los dos modos; textos en `copy.py`.
- [ ] `verify.py --fast` y las pruebas nuevas en verde; bitácora actualizada.

---

## 9. Riesgos

1. **Ningún modelo cumple las metas hoy.** Con el ETS (P 0,535, R 0,176 en prueba), cerca de la mitad de los anticipados no se cumplen y más de 8 de cada 10 episodios llegan sin aviso. La sombra sirve para **medir** quién mejora en vivo, no garantiza que alguno mejore. Los confirmados por lectura siguen siendo la defensa principal.
2. **XGBoost y RF avisan casi siempre** (86–100 % de las lecturas). En sombra no molestan al operador, pero llenan `alerts` de avisos sombra. La regla de % de avisos (F6.2) impide promoverlos. Si el volumen molesta, se limitan a un aviso sombra por episodio (ya incluido) y se puede apagar un modelo de la sombra.
3. **Costo y entorno de la LSTM:** TensorFlow pesa más de 500 MB, no está en el `.venv` y en Windows tiene el problema de orden de importación. Por eso va en un worker aparte y opcional. Sin él, la comparación es de cuatro modelos y la pantalla lo dice.
4. **Volumen:** cinco modelos multiplican por 5 las predicciones (≈ 750.000 filas por reproducción completa en aumentado). Hacen falta índices y, si crece, partición por mes (D9).
5. **Comparación justa:** todos los modelos deben ver las mismas lecturas, los mismos episodios y la misma histéresis. Si un modelo estuvo caído, sus métricas se calculan solo sobre los episodios en que estuvo disponible, y la pantalla muestra la cobertura.
6. **Datos de detectores portátiles, irregulares y con huecos.** Sin archivos nuevos en la bandeja, el "en vivo" solo se ve en reproducción.
7. **MLflow con sqlite** sirve para una máquina. En despliegue (Plan 09) pasa a PostgreSQL. La caché local cubre las caídas.
8. **Modo aumentado:** las copias de meses reales no aportan información nueva (Plan 17.9.2). Sus modelos son para comparar, no para operar.

---

## 10. Decisiones abiertas para Alejo

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| D1 | Qué modelo **arranca** en producción (los otros cuatro en sombra) | ETS / persistencia / LSTM / XGBoost / RF | **ETS**: el de mejor precisión y avisos acotados (10 %). La LSTM (F1 0,307) es la candidata natural a ganarle en sombra |
| D2 | Un juego de modelos por variante o compartido | separados / compartidos | **Separados** (`vigia-aviso-real-*` y `vigia-aviso-aumentado-*`) |
| D3 | Qué anticipados de producción se notifican en vivo | ninguno / actuar y evacuar / todos | **Actuar y evacuar**; vigilar solo en pantalla |
| D4 | Dónde escribe la reproducción del modo real | mismo esquema con `run_mode` y borrado por corrida / esquema aparte | **Mismo esquema, marcado** |
| D5 | Avisos históricos de `backfill_eventos` | conservar / borrar al cerrar F5 | **Borrarlos** al cerrar F5 |
| D6 | Frecuencia del worker | cada 6 min / por evento del ETL | **6 min**, más un disparo al terminar el ETL de la bandeja |
| D7 | Calendario de reentrenamiento | mensual con datos nuevos / por disparador / manual | **Por disparador + mensual con datos nuevos**; con los datos de hoy, manual |
| D8 | Workers del modo aumentado y worker TF | siempre / bajo demanda | **Bajo demanda** (perfiles de compose) |
| D9 | Promoción | propuesta automática + clic humano / automática sin intervención | **Propuesta + clic** de analista o admin; nunca automática en seguridad minera |
| D10 | Reglas de promoción | valores de F6.2 (20 episodios, +0,02 F1, recall no menor, ≤ 1,5× avisos) / otros | Los de F6.2, ajustables en `app_settings` |
| D11 | ¿Se apaga algún modelo de la sombra? | correr los 5 / excluir XGBoost y RF hasta recalibrarlos | **Correr los 5**: es la forma de ver en vivo cómo se comportan; se apaga uno solo si el volumen molesta |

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
Reglas: el worker nunca entrena; TODOS los modelos (persistencia, ETS, XGBoost, RF, LSTM) predicen y se
guardan con modelo+versión+rol; solo el alias «produccion» (uno por variante) avisa a operación y notifica;
los de sombra solo los ve analista/admin y nunca notifican; fallos aislados por modelo; LSTM en worker
con TensorFlow aparte o "no disponible", nunca un respaldo con su nombre; paridad lote = en vivo
obligatoria; sin relleno con 0.0; sin fuga (train_end + embargo < issued_at); hora del dato; un solo
punto de variante (app/core/data_variant.py); modo aumentado y reproducción nunca notifican; promoción
solo con las reglas de F6 y clic humano, con auditoría y rollback; nunca Base.metadata.create_all
(solo Alembic); textos en copy.py; CSS solo con tokens; no borrar corridas de mlruns.
Usa las decisiones D1–D11 que Alejo haya fijado. Prohibido desactivar o saltar pruebas para pasar.
```

# Aviso anticipado: comparación de modelos

Generado: `2026-12-13T16:56:19Z` · commit base `74d70f0` · MLflow `http://localhost:5000` · experimento `vigia-aviso-anticipado`

## Qué se mide

- **Evento**: una lectura supera un umbral normativo de su gas (Decreto 1886, `THRESHOLD_SEED`), comparando la lectura del momento (convención del diagnóstico G1).
- **Etiqueta** y(t)=1 si hay evento del mismo sensor y gas en **[t+5, t+10] min**. Las filas que ya están en evento en t se excluyen del entrenamiento y la evaluación (no se premia la persistencia trivial).
- **Sin fuga**: medias, máximos, desviaciones y retardos usan `shift(1)` (solo lecturas anteriores a t) dentro de tramos continuos (huecos > 30 min cortan la serie). La lectura de t solo entra como `prox_now`/`delta_now`.
- **Split temporal** (pliegues G1): entrenamiento < 2025-10-01, validación hasta 2025-12-01 (umbral de decisión, parada temprana), prueba final 2025-12. Embargo de 10 min antes de cada corte.
- **Recall de eventos**: episodios con un aviso emitido entre 10 y 5 min antes del inicio / todos los episodios. **Precisión de avisos**: avisos seguidos de evento en ≤10 min. **Anticipación**: desde el primer aviso de la racha que cubre el episodio.

Filas: entrenamiento 10066 (7951 usadas, 370 positivas), validación 2528, prueba 1300. Episodios: entrenamiento 99, validación 55, prueba 17.

## Resultado en la prueba final (2025-12)

Metas: recall ≥ 0.95, precisión ≥ 0.9, F1 ≥ 0.92, anticipación ≥ 5 min (ventana 5–10).

| Modelo | Precisión | Recall | F1 | Anticipación media (min) | Mediana (min) | Avisos (% filas) | Episodios avisados | Cumple metas |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Persistencia (pura) | 0.000 | 0.000 | 0.000 | — | — | 0 (0 %) | 0/17 | no (cumple: ninguna) |
| Persistencia (cercanía, umbral en val.) | 0.500 | 0.176 | 0.261 | 8.7 | 5.0 | 32 (4 %) | 3/17 | no (cumple: lead) |
| ETS Holt (pura: pronóstico 6/12 min ≥ umbral) | 0.552 | 0.118 | 0.194 | 5.5 | 5.5 | 58 (8 %) | 2/17 | no (cumple: lead) |
| ETS Holt (umbral en val.) | 0.535 | 0.176 | 0.265 | 5.7 | 6.0 | 71 (10 %) | 3/17 | no (cumple: lead) |
| XGBoost | 0.108 | 0.882 | 0.192 | 28.5 | 25.0 | 744 (100 %) | 15/17 | no (cumple: lead) |
| Random Forest | 0.110 | 0.765 | 0.192 | 21.6 | 20.0 | 639 (86 %) | 13/17 | no (cumple: lead) |
| LSTM | 0.228 | 0.471 | 0.307 | 18.4 | 16.0 | 180 (24 %) | 8/17 | no (cumple: lead) |

## Detalle

| Modelo | Umbral decisión | Recall anticipables | AUC fila val | AUC fila test | P fila | R fila | F1 fila | Val F1 eventos | Test F1 (reajuste train+val) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistencia (pura) | 1.0000 | 0.000 | 0.763 | 0.680 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| Persistencia (cercanía, umbral en val.) | 0.9750 | 0.200 | 0.763 | 0.680 | 0.419 | 0.178 | 0.250 | 0.400 | — |
| ETS Holt (pura: pronóstico 6/12 min ≥ umbral) | 1.0000 | 0.133 | 0.775 | 0.717 | 0.481 | 0.356 | 0.409 | 0.123 | 0.194 |
| ETS Holt (umbral en val.) | 0.9592 | 0.200 | 0.775 | 0.717 | 0.485 | 0.438 | 0.460 | 0.402 | 0.265 |
| XGBoost | 0.0006 | 1.000 | 0.504 | 0.512 | 0.150 | 1.000 | 0.261 | 0.198 | 0.192 |
| Random Forest | 0.0777 | 0.867 | 0.593 | 0.481 | 0.158 | 0.890 | 0.269 | 0.216 | 0.205 |
| XGBoost variante B (incluye filas en evento) | 0.5031 | — | — | — | 0.819 | 0.826 | 0.823 | — | — |
| LSTM | 0.5668 | 0.533 | 0.741 | 0.553 | 0.290 | 0.521 | 0.373 | 0.331 | 0.318 |

La variante B entrena y evalúa incluyendo filas que ya están en evento en t (como el esquema anterior): su F1 por fila alto viene de reconocer que el evento sigue, no de anticiparlo. Se deja solo como referencia.

## Por gas (prueba final)

| Modelo | Gas | Episodios | Avisados | Recall | Avisos | Precisión | F1 | Anticipación media |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Persistencia (cercanía, umbral en val.) | CO2 | 7 | 0 | 0.000 | 0 | 0.000 | 0.000 | — |
| Persistencia (cercanía, umbral en val.) | H2S | 2 | 0 | 0.000 | 0 | 0.000 | 0.000 | — |
| Persistencia (cercanía, umbral en val.) | O2 | 8 | 3 | 0.375 | 32 | 0.500 | 0.429 | 8.7 |
| ETS Holt (umbral en val.) | CO | 0 | 0 | 0.000 | 1 | 0.000 | 0.000 | — |
| ETS Holt (umbral en val.) | CO2 | 7 | 0 | 0.000 | 16 | 0.562 | 0.000 | — |
| ETS Holt (umbral en val.) | H2S | 2 | 0 | 0.000 | 24 | 0.250 | 0.000 | — |
| ETS Holt (umbral en val.) | O2 | 8 | 3 | 0.375 | 30 | 0.767 | 0.504 | 5.7 |
| XGBoost | CH4 | 0 | 0 | 0.000 | 128 | 0.000 | 0.000 | — |
| XGBoost | CO | 0 | 0 | 0.000 | 65 | 0.000 | 0.000 | — |
| XGBoost | CO2 | 7 | 6 | 0.857 | 173 | 0.202 | 0.327 | 26.8 |
| XGBoost | H2S | 2 | 2 | 1.000 | 181 | 0.061 | 0.115 | 24.0 |
| XGBoost | NO2 | 0 | 0 | 0.000 | 46 | 0.000 | 0.000 | — |
| XGBoost | O2 | 8 | 7 | 0.875 | 151 | 0.225 | 0.358 | 31.1 |
| Random Forest | CH4 | 0 | 0 | 0.000 | 66 | 0.000 | 0.000 | — |
| Random Forest | CO | 0 | 0 | 0.000 | 61 | 0.000 | 0.000 | — |
| Random Forest | CO2 | 7 | 6 | 0.857 | 167 | 0.204 | 0.329 | 22.8 |
| Random Forest | H2S | 2 | 2 | 1.000 | 178 | 0.062 | 0.116 | 24.0 |
| Random Forest | NO2 | 0 | 0 | 0.000 | 45 | 0.000 | 0.000 | — |
| Random Forest | O2 | 8 | 5 | 0.625 | 122 | 0.205 | 0.309 | 19.2 |
| LSTM | CO2 | 7 | 2 | 0.286 | 48 | 0.208 | 0.241 | 15.0 |
| LSTM | H2S | 2 | 0 | 0.000 | 12 | 0.000 | 0.000 | — |
| LSTM | O2 | 8 | 6 | 0.750 | 120 | 0.258 | 0.384 | 19.5 |

CH4: casi sin episodios en todo el histórico (2 inicios, ninguno en la prueba final); no hay soporte para medir el aviso de metano.

## Lectura de los resultados

- **Ningún modelo cumple las metas** de recall, precisión y F1 en la prueba final.
- Mejor F1 de eventos: **LSTM** (0.307, precisión 0.228, recall 0.471, avisos en el 24 % de las lecturas).
- XGBoost: AUC por fila 0.504 en validación y 0.512 en prueba (0,5 = azar). El umbral elegido en validación termina avisando en el 100 % de las lecturas: su recall alto sale de avisar casi siempre, no de anticipar.
- Random Forest: AUC por fila 0.593 en validación y 0.481 en prueba (0,5 = azar). El umbral elegido en validación termina avisando en el 86 % de las lecturas: su recall alto sale de avisar casi siempre, no de anticipar.
- Causa principal: cambio de régimen entre bloques. El entrenamiento (2024-11) es casi todo H2S; validación y prueba (2025-10 a 2025-12) son sobre todo O2 bajo y CO2 alto. Lo aprendido de una campaña no se traslada a la siguiente; la cercanía al umbral (persistencia/ETS) sí conserva señal (AUC ≈ 0,68–0,78), pero con poco recall.
- La variante B muestra de dónde venía el 0,99 anterior: incluir lecturas que ya están en evento hace que el modelo solo tenga que reconocer que el evento sigue.
- LSTM: es un clasificador Keras (tensorflow) sobre las últimas 12 lecturas, entrenado aquí. El adaptador LSTM de pronóstico de Vigía (`ml_core/forecasting/adapters/neural.py`) sigue sin poder evaluarse: necesita torch, que no está instalado, y la compuerta G1 (w=12) lo excluye por contexto mínimo 30.
- Lo que más ayudaría: más meses con eventos de cada gas, marcar las pruebas funcionales (bump tests) para excluirlas, y validar con más de un bloque por gas.

## Rasgos más usados (XGBoost)

- `std_3`: 0.169
- `max_12`: 0.086
- `lag3`: 0.078
- `min_since_event`: 0.072
- `lag2`: 0.069
- `max_3`: 0.066
- `mean_6`: 0.053
- `std_6`: 0.050
- `mean_12`: 0.043
- `delta_now`: 0.037

## Cómo reproducir

```
python scripts/train_early_warning.py
```

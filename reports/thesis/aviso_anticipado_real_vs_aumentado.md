# Aviso anticipado: entrenamiento con datos reales vs con data augmentation

Generado: `2026-12-13T20:48:29Z` · MLflow `http://localhost:5000` · experimento `vigia-aviso-anticipado` (tag `dataset_variant`)

Validación (2025-10/11) y prueba (2025-12) son las **mismas lecturas reales** en las dos variantes; solo cambia el conjunto de entrenamiento. El umbral de decisión se elige en la validación real.

## Filas sintéticas

- Dataset `_24m`: 176738 filas, 13854 reales y 162884 sintéticas.
- Excluidas por mes destino en validación/prueba o después: 17037.
- Excluidas por mes origen en validación/prueba (copias de lo evaluado): 42118.
- Excluidas sin bloque en el manifiesto: 0.
- Excluidas por chocar en hora con una lectura real: 0.
- **Usadas en el entrenamiento: 103729** (más las lecturas reales de entrenamiento).

## Prueba final (2025-12, lecturas reales)

Metas: recall ≥ 0.95, precisión ≥ 0.90, F1 ≥ 0.92, anticipación ≥ 5 min.

| Modelo | Entrenado con | Precisión | Recall | F1 | Anticipación media (min) | Avisos (% lecturas) | Cumple metas |
|---|---|---:|---:|---:|---:|---:|---|
| Persistencia (cercanía, umbral en val.) | real | 0.500 | 0.176 | 0.261 | 8.7 | 4 % | no (cumple: lead) |
| Persistencia (cercanía, umbral en val.) | aumentado | 0.500 | 0.176 | 0.261 | 8.7 | 4 % | no (cumple: lead) |
| ETS Holt (umbral en val.) | real | 0.535 | 0.176 | 0.265 | 5.7 | 10 % | no (cumple: lead) |
| ETS Holt (umbral en val.) | aumentado | 0.535 | 0.176 | 0.265 | 5.7 | 10 % | no (cumple: lead) |
| XGBoost | real | 0.108 | 0.882 | 0.192 | 28.5 | 100 % | no (cumple: lead) |
| XGBoost | aumentado | 0.108 | 0.882 | 0.192 | 28.5 | 100 % | no (cumple: lead) |
| Random Forest | real | 0.110 | 0.765 | 0.192 | 21.6 | 86 % | no (cumple: lead) |
| Random Forest | aumentado | 0.106 | 0.824 | 0.188 | 25.0 | 97 % | no (cumple: lead) |
| LSTM | real | 0.228 | 0.471 | 0.307 | 18.4 | 24 % | no (cumple: lead) |
| LSTM | aumentado | 0.105 | 0.882 | 0.188 | 24.3 | 91 % | no (cumple: lead) |

## AUC por fila (validación / prueba)

| Modelo | Real | Aumentado |
|---|---|---|
| Persistencia (cercanía, umbral en val.) | 0.763 / 0.680 | 0.763 / 0.680 |
| ETS Holt (umbral en val.) | 0.775 / 0.717 | 0.775 / 0.717 |
| XGBoost | 0.504 / 0.512 | 0.481 / 0.578 |
| Random Forest | 0.593 / 0.481 | 0.517 / 0.498 |
| LSTM | 0.741 / 0.553 | 0.581 / 0.457 |

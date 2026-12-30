# Todos los modelos: datos reales, meses clonados y copias con variaciones

Unidades oficiales del Decreto 1886. El umbral se elige en 2025-10/11 y la prueba es 2025-12, siempre con
las mismas lecturas reales (1300 lecturas, 17 episodios). Las redes se repitieron 8 veces con semillas
distintas: se muestra media ± desviación. Etiqueta: evento entre 5 y 10 minutos después.

## Con qué se entrenó

| Entrenamiento | Filas | Ejemplos de peligro | De ellos, distintos |
|---|---:|---:|---:|
| Real | 7951 | 370 | 368 |
| Aumentado (meses clonados) | 89539 | 3690 | 368 |
| Copias con variaciones | 79211 | 3637 | 3609 |

## F1 por episodio

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 0.192 | 0.192 | 0.192 |
| Persistencia | 0.261 | 0.261 | 0.261 |
| ETS (Holt) | 0.265 | 0.265 | 0.390 |
| XGBoost | 0.192 | 0.192 | 0.204 |
| Random Forest | 0.190 | 0.188 | 0.137 |
| LSTM (recurrente) | 0.277 ± 0.044 | 0.194 ± 0.008 | 0.204 ± 0.016 |
| GRU (recurrente) | 0.243 ± 0.094 | 0.197 ± 0.025 | 0.202 ± 0.023 |
| CNN 1D | 0.176 ± 0.061 | 0.167 ± 0.023 | 0.176 ± 0.017 |
| Transformer | 0.182 ± 0.014 | 0.194 ± 0.013 | 0.193 ± 0.026 |

## Episodios avisados a tiempo (recall)

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 0.88 | 0.88 | 0.88 |
| Persistencia | 0.18 | 0.18 | 0.18 |
| ETS (Holt) | 0.18 | 0.18 | 0.29 |
| XGBoost | 0.88 | 0.88 | 0.29 |
| Random Forest | 0.76 | 0.82 | 0.24 |
| LSTM (recurrente) | 0.40 ± 0.09 | 0.88 ± 0.00 | 0.86 ± 0.04 |
| GRU (recurrente) | 0.41 ± 0.12 | 0.76 ± 0.10 | 0.79 ± 0.10 |
| CNN 1D | 0.48 ± 0.21 | 0.74 ± 0.13 | 0.69 ± 0.13 |
| Transformer | 0.73 ± 0.07 | 0.79 ± 0.09 | 0.67 ± 0.19 |

## Precisión de los avisos

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 0.11 | 0.11 | 0.11 |
| Persistencia | 0.50 | 0.50 | 0.50 |
| ETS (Holt) | 0.54 | 0.54 | 0.58 |
| XGBoost | 0.11 | 0.11 | 0.16 |
| Random Forest | 0.11 | 0.11 | 0.10 |
| LSTM (recurrente) | 0.21 ± 0.03 | 0.11 ± 0.00 | 0.12 ± 0.01 |
| GRU (recurrente) | 0.18 ± 0.08 | 0.11 ± 0.02 | 0.12 ± 0.01 |
| CNN 1D | 0.11 ± 0.05 | 0.09 ± 0.01 | 0.10 ± 0.01 |
| Transformer | 0.10 ± 0.01 | 0.11 ± 0.01 | 0.11 ± 0.01 |

## Proporción de lecturas con aviso

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 1.00 | 1.00 | 1.00 |
| Persistencia | 0.04 | 0.04 | 0.04 |
| ETS (Holt) | 0.10 | 0.10 | 0.09 |
| XGBoost | 1.00 | 1.00 | 0.16 |
| Random Forest | 0.84 | 0.98 | 0.21 |
| LSTM (recurrente) | 0.23 ± 0.01 | 0.94 ± 0.08 | 0.84 ± 0.08 |
| GRU (recurrente) | 0.29 ± 0.14 | 0.72 ± 0.11 | 0.76 ± 0.18 |
| CNN 1D | 0.42 ± 0.28 | 0.77 ± 0.19 | 0.64 ± 0.17 |
| Transformer | 0.77 ± 0.10 | 0.85 ± 0.15 | 0.62 ± 0.18 |

## AUC por lectura (0,5 = azar; no depende del umbral)

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 0.500 | 0.500 | 0.500 |
| Persistencia | 0.680 | 0.680 | 0.680 |
| ETS (Holt) | 0.717 | 0.717 | 0.719 |
| XGBoost | 0.515 | 0.573 | 0.567 |
| Random Forest | 0.487 | 0.500 | 0.525 |
| LSTM (recurrente) | 0.550 ± 0.011 | 0.423 ± 0.051 | 0.469 ± 0.044 |
| GRU (recurrente) | 0.550 ± 0.077 | 0.469 ± 0.052 | 0.471 ± 0.073 |
| CNN 1D | 0.450 ± 0.079 | 0.401 ± 0.037 | 0.439 ± 0.035 |
| Transformer | 0.392 ± 0.050 | 0.474 ± 0.047 | 0.508 ± 0.029 |

## Precisión media por lectura (azar = 0.150)

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | — | — | — |
| Persistencia | 0.303 | 0.303 | 0.303 |
| ETS (Holt) | 0.342 | 0.342 | 0.349 |
| XGBoost | 0.146 | 0.169 | 0.165 |
| Random Forest | 0.137 | 0.145 | 0.150 |
| LSTM (recurrente) | 0.171 ± 0.005 | 0.128 ± 0.018 | 0.144 ± 0.015 |
| GRU (recurrente) | 0.173 ± 0.030 | 0.139 ± 0.019 | 0.139 ± 0.019 |
| CNN 1D | 0.138 ± 0.022 | 0.121 ± 0.010 | 0.127 ± 0.008 |
| Transformer | 0.122 ± 0.016 | 0.147 ± 0.023 | 0.165 ± 0.021 |

## Anticipación media, minutos

| Modelo | Real | Aumentado | Con variaciones |
|---|---:|---:|---:|
| Avisar siempre (referencia) | 28.5 | 28.5 | 28.5 |
| Persistencia | 8.7 | 8.7 | 8.7 |
| ETS (Holt) | 5.7 | 5.7 | 10.0 |
| XGBoost | 28.5 | 28.5 | 16.8 |
| Random Forest | 21.6 | 26.4 | 10.5 |
| LSTM (recurrente) | 17.2 ± 1.8 | 26.5 ± 1.7 | 26.7 ± 1.3 |
| GRU (recurrente) | 19.5 ± 4.9 | 23.2 ± 2.7 | 24.4 ± 3.3 |
| CNN 1D | 21.6 ± 3.0 | 25.0 ± 3.0 | 22.9 ± 3.0 |
| Transformer | 25.2 ± 2.3 | 24.8 ± 3.0 | 23.4 ± 2.8 |

## Diferencia del aumento en las redes (F1 aumentado − real)

| Red | Clonado − real | Variado − real |
|---|---:|---:|
| LSTM (recurrente) | -0.082 [-0.108, -0.052] | -0.072 [-0.099, -0.041] |
| GRU (recurrente) | -0.046 [-0.105, +0.020] | -0.041 [-0.099, +0.024] |
| CNN 1D | -0.009 [-0.051, +0.033] | +0.000 [-0.040, +0.041] |
| Transformer | +0.012 [+0.000, +0.025] | +0.011 [-0.008, +0.029] |

Entre corchetes, intervalo del 95 % según las semillas. No incluye la incertidumbre de tener solo 17
episodios de prueba: un episodio más o menos cambia el recall en 6 puntos.

## Límites

- Los meses clonados que caen en validación o prueba, o que copian esos meses, se excluyen. Usarlos inflaría el resultado.
- «Con variaciones» es un ensayo con parámetros fijados de antemano (magnitud ±20 %, ruido 5 %, ritmo ±15 %).
- Las corridas de septiembre (GRU con F1 0,45) contaban por lectura, no por episodio, y no son comparables.

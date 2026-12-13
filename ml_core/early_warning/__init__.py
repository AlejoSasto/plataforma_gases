"""Aviso anticipado: clasificadores que avisan 5–10 min antes de un cruce normativo.

Diferencia con el pipeline de pronóstico (ml_core.forecasting): aquí la salida
es una sola puntuación de "habrá evento pronto" por lectura, no cuantiles.

- labels: evento, cercanía al umbral, tramos continuos y etiqueta desplazada.
- features: rasgos sin fuga (ventanas móviles solo con lecturas anteriores a t).
- metrics: métricas por episodio y por fila.
- models: XGBoost, bosque aleatorio, persistencia, ETS (Holt) y LSTM.
"""

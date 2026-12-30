FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# Laboratorio: ETS y LightGBM. El resto del zoo sigue en requirements-ml.txt.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "statsforecast>=1.7.0,<3" "lightgbm>=4.3.0,<5"

COPY app/ ./app/
COPY ml_core/ ./ml_core/
COPY migrations/ ./migrations/
# Ayuda y asistente leen el manual desde aquí.
COPY docs/manual/ ./docs/manual/
COPY alembic.ini .

EXPOSE 8000

CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--timeout", "120", "app.main:app"]

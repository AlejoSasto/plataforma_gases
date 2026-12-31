# Vigía — Plataforma de monitoreo y predicción de gases

Monolito FastAPI + Jinja2 + PostgreSQL (tesis). En la UI la marca de trabajo es **Vigía · Gases en la mina**.

Documentación canónica:

| Documento | Contenido |
|-----------|-----------|
| [`planes/CONTEXTO_SISTEMA.md`](planes/CONTEXTO_SISTEMA.md) | Estado real del código |
| [`planes/00_INDICE_Y_ROADMAP.md`](planes/00_INDICE_Y_ROADMAP.md) | Mapa y compuertas 14–22 |
| [`planes/21_SISTEMA_DE_DISENO_VIGIA.md`](planes/21_SISTEMA_DE_DISENO_VIGIA.md) | Identidad visual |
| [`planes/BITACORA_BUCLE.md`](planes/BITACORA_BUCLE.md) | Bitácora de ejecución |

## Requisitos

- Python 3.11+
- Docker / Docker Compose

## Arranque con Docker (recomendado)

1. Copia la configuración:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Abre `.env` y escribe `SUPERADMIN_PASSWORD` (8 caracteres o más). Es la contraseña con la que vas a ingresar.
   Para usar el asistente escribe también tu propia `GEMINI_API_KEY`; sin ella, pon `ASSISTANT_PROVIDER=off`.
3. Enciende todo:

   ```powershell
   docker compose up -d --build
   ```

4. Entra a http://localhost:8000/ingresar con `admin@vigia.local` y esa contraseña.

La primera vez tarda varios minutos: arma la aplicación, crea las tablas, los roles, los gases y el
usuario, y carga las lecturas reales con sus avisos. Los datos aumentados se cargan después, con la
app ya encendida. Las siguientes veces solo se aplica lo que falte; no se tocan datos ni contraseñas.

Si algo falla, el motivo sale en:

```powershell
docker compose logs preparar
```

### Empezar de cero

**Borra toda la base de ese computador**: usuarios, avisos y lecturas cargadas después.

```powershell
docker compose down -v
```

```powershell
docker compose up -d --build
```

También hace falta si cambiaste `DB_PASSWORD` después de la primera vez: la base conserva la contraseña con la que se creó.

### Puertos

| Servicio | Puerto host |
|----------|-------------|
| App | 8000 |
| Postgres | 5433 |
| MLflow | 5000 |

Tras cambiar código Python montado: `docker compose restart app` (Gunicorn no recarga solo).

### Acceso en desarrollo

Credenciales locales (solo DEV):

- Correo: `admin@vigia.local`
- Contraseña: la de `SUPERADMIN_PASSWORD` en `.env` (no se documenta aquí)
- Entrada: http://localhost:8000/ingresar

Docker crea ese usuario la primera vez. Para cambiar su contraseña después, edita `.env` y ejecuta
`docker compose run --rm preparar python scripts/create_superadmin.py`.  
`python scripts/audit_demo_data.py` debe salir limpio (sin `@example.com`).

## Arranque local (app en el host)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env

docker compose up -d db
alembic upgrade head
python scripts/seed_roles_permissions.py
python scripts/seed_catalog.py
python scripts/create_superadmin.py

python scripts/load_processed_dataset.py --consolidado   # solo datos reales

uvicorn app.main:app --reload
```

`DATABASE_URL` en el host usa `localhost:5433`. Dentro de Compose, la app habla con `db:5432`.

## Verificación

```bash
python scripts/verify.py --plan 18
python scripts/verify.py --plan 19
python scripts/verify.py --fast
# E2E (app en :8000):
python -m pytest -q tests/e2e/test_login_playwright.py tests/e2e/test_aceptacion_tareas.py
```

DB de pruebas: `proyecto_gases_test` (`TEST_DATABASE_URL`). Nunca apunta a la DB de desarrollo.

## Reconstruir la plataforma con datos reales

```bash
python scripts/build_real_platform.py --confirm
```

También: `make real`. Es idempotente. Si un paso falla, se detiene y dice cuál. El informe queda en `reports/real_platform/build_report.md`.

## Estado de planes (resumen)

- **01–08, 11–13:** base / historial (varios supersedidos por 15–20).
- **15–20:** implementados en código (G0 6/12/18 min; Alembic `c1d2e3f4a5b6`).
- **21–22:** sistema de diseño Vigía aplicado (tokens, riel, login SVG, sin CDN).
- **Login seguro:** `POST /ingresar`, CSRF, sin clave en la URL.
- **09 / resto de 10:** pendientes (despliegue edge-first; k6, HSTS prod, …).
- **Humano:** visto G0 del director; sesiones SUS en mina.

## Convenciones

- Módulos en `app/modules/<nombre>/` (`models`, `schemas`, `service`, `router`, …).
- UI: solo tokens Vigía; recursos locales; textos desde `app/shared/copy.py`.
- Commits sugeridos: `feat(<módulo>): <plan>.<fase>.<paso> <descripción>`.

Mockups navegables:

```bash
python -m http.server 8765 --directory mockups/vigia-design-kit/mockups
```

# Unidades oficiales de los gases

Vigía guarda lecturas, límites y avisos en la unidad del Decreto 1886 de 2015
([texto consolidado](https://gestornormativo.creg.gov.co/gestor/entorno/docs/decreto_1886_2015.htm)).

| Gas | Unidad | Artículo | Conversión al cargar |
|-----|--------|----------|----------------------|
| CO₂ | ppm | 39 | % vol × 10 000 |
| CO, H₂S, NO₂ | ppm | 39 | ninguna |
| O₂ | % vol | 38 | ninguna |
| CH₄ | % vol | 53 | % LEL × 0,05 (el decreto equipara 1,0 % con 20 % LEL) |

## Actualizar una base existente

```bash
alembic upgrade head
python scripts/rebuild_events.py --from-db --persist
python scripts/backfill_historical_alerts.py --variant real --confirm
```

Para los datos aumentados, repetir los dos últimos con `VIGIA_BATCH_VARIANT=aumentado`
y `--variant aumentado`. Los avisos existentes se conservan y solo se agregan los que faltan.

Los episodios comparan cada lectura con el límite, también en los límites que la
norma define como promedio de 8 horas o de 15 minutos. Es un criterio preventivo.

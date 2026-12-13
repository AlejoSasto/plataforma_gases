"""B9/B10: ninguna página muestra 'nan' ni minutos crudos de 4+ cifras."""

from __future__ import annotations

import re

import pytest

from app.shared.freshness import humanize_age


def test_humanize_age_basico():
    assert humanize_age(59) == "hace 59 min"
    assert humanize_age(61) == "hace 1 h"
    assert humanize_age(3000) == "hace 2 días"


@pytest.mark.integration
def test_rutas_sin_nan_ni_minutos_crudos(client, admin_user):
    user, password = admin_user
    assert client.post("/auth/login", json={"email": user.email, "password": password}).status_code == 200
    rutas = ["/", "/avisos", "/zonas", "/historial", "/resumen", "/informes", "/mi-cuenta"]
    bad_nan = re.compile(r"(>nan<|\snan:|·\snan|nan</)", re.I)
    bad_min = re.compile(r"\d{4,}\s*min")
    for path in rutas:
        res = client.get(path, follow_redirects=True)
        if res.status_code in {401, 403, 404}:
            continue
        body = res.text
        assert res.status_code < 500, path
        assert not bad_nan.search(body), f"nan en {path}"
        assert not bad_min.search(body), f"minutos crudos en {path}"

from datetime import datetime, timezone

from app.shared.freshness import humanize_age


def test_humanize_age_rangos():
    assert humanize_age(0) == "hace 0 min"
    assert humanize_age(59) == "hace 59 min"
    assert humanize_age(60) == "hace 1 h"
    assert humanize_age(61) == "hace 1 h"
    assert humanize_age(3000) == "hace 2 días"
    latest = datetime(2023, 3, 31, 19, 42, tzinfo=timezone.utc)
    out = humanize_age(600_000, latest=latest)
    assert "2023" in out or "31" in out

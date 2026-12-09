"""El menú no repite íconos (Plan 27.3)."""

from app.shared.icons import NAV_ICON


def test_nav_icons_are_unique() -> None:
    values = list(NAV_ICON.values())
    assert len(values) == len(set(values))

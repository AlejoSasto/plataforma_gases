import pytest

from ml_core.domain.thresholds import is_violation, levels_for_gas

pytestmark = pytest.mark.plan(15)


def test_threshold_direction_below() -> None:
    o2 = [t for t in levels_for_gas("O2") if t.level == "evacuar" and t.direction == "below"][0]
    assert o2.direction == "below"
    assert is_violation(19.0, o2)
    assert not is_violation(20.5, o2)

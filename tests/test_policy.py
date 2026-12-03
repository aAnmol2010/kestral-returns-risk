import pytest
from kestrel.policy import recommend

def test_call_break_even_and_never_hold():
    assert recommend(0.10)['action'] == 'dispatch'
    r = recommend(0.20)
    assert r['action'] == 'call_before_dispatch'
    assert r['expected_call_net_saving_inr'] == pytest.approx(35.5)
    assert r['automatic_hold'] is False
    assert recommend(1)['automatic_hold'] is False

@pytest.mark.parametrize('value', [-.1, 1.1, float('nan')])
def test_invalid_probability_rejected(value):
    with pytest.raises(ValueError): recommend(value)

def test_exact_cost_boundary_agrees_with_offline_selection():
    import math
    from kestrel.policy import CALL_THRESHOLD
    assert recommend(CALL_THRESHOLD)['action']=='dispatch'
    assert recommend(math.nextafter(CALL_THRESHOLD,1))['action']=='call_before_dispatch'
    assert recommend(math.nextafter(CALL_THRESHOLD,0))['action']=='dispatch'

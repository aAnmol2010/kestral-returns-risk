"""Policy v4.1 planning economics, not a causal claim."""
import math
RETURN_COST = 1150
CALL_COST = 45
CALL_EFFECT = .35
CALL_THRESHOLD = CALL_COST / (CALL_EFFECT * RETURN_COST)

def recommend(probability):
    p = float(probability)
    if not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError('Probability must be finite and between zero and one')
    net = p * CALL_EFFECT * RETURN_COST - CALL_COST
    return {'action': 'call_before_dispatch' if p > CALL_THRESHOLD else 'dispatch',
            'automatic_hold': False,
            'call_threshold': CALL_THRESHOLD,
            'expected_return_cost_inr': round(p * RETURN_COST, 2),
            'expected_call_net_saving_inr': round(net, 2),
            'assumed_call_effect': CALL_EFFECT,
            'instruction': 'Offer a confirmation call without delaying promised dispatch.' if p > CALL_THRESHOLD else 'Dispatch on schedule; normal service and return rights apply.',
            'caveat': 'Planning estimate using the historical 35% pilot effect; realized savings are unproven.'}

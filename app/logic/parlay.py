from __future__ import annotations

from typing import List, Dict
import math


PAYOUTS_POWER = {2: 3.0, 3: 5.0, 4: 10.0, 5: 20.0}
PAYOUTS_FLEX = {
    3: {"all": 2.25, "one_miss": 1.25},
    4: {"all": 5.0, "one_miss": 1.5},
    5: {"all": 10.0, "one_miss": 2.0},
}


def correlation_penalty(legs: List[Dict]) -> float:
    """
    Penalize parlays with overlapping players/stat types to reduce overcounting.
    """
    seen = {}
    penalty = 1.0
    for leg in legs:
        key = (leg.get("playerId"), leg.get("statType"))
        if key in seen:
            penalty *= 0.9
        seen[key] = True
    return penalty


def parlay_ev(legs: List[Dict], parlay_type: str = "power") -> Dict[str, float]:
    n = len(legs)
    probs = [max(min(leg.get("probability", 0.5), 0.99), 0.01) for leg in legs]
    penalty = correlation_penalty(legs)
    adj_probs = [p * penalty for p in probs]

    if parlay_type == "power":
        payout = PAYOUTS_POWER.get(n, 0)
        hit_prob = math.prod(adj_probs)
        ev = hit_prob * payout - (1 - hit_prob)
        return {"hit_probability": hit_prob, "payout": payout, "expected_value": ev}

    # flex payouts with partial credit
    if n not in PAYOUTS_FLEX:
        return {"hit_probability": 0.0, "payout": 0.0, "expected_value": -1.0}

    hit_prob = math.prod(adj_probs)
    one_miss_prob = 0.0
    # approximate one-miss probability as sum over each miss independently (upper bound)
    for i, p in enumerate(adj_probs):
        miss_i = (1 - p)
        others = math.prod([adj_probs[j] for j in range(n) if j != i])
        one_miss_prob += miss_i * others

    payouts = PAYOUTS_FLEX[n]
    ev = hit_prob * payouts["all"] + one_miss_prob * payouts["one_miss"] - (1 - hit_prob - one_miss_prob)
    return {"hit_probability": hit_prob, "payout": payouts["all"], "expected_value": ev}


"""
Sportsbook Devigging & Odds Conversion Module

Supports:
- Odds conversion (American <-> Decimal <-> Implied Probability)
- Devigging methods:
  1. Multiplicative (Proportional)
  2. Additive
  3. Power Method
  4. Shin's Implied Probabilities Method
"""

import numpy as np
from scipy.optimize import brentq


def american_to_decimal(american_odds: float) -> float:
    """Converts American odds (e.g., -110, +150) to Decimal odds."""
    if american_odds > 0:
        return 1.0 + (american_odds / 100.0)
    elif american_odds < 0:
        return 1.0 + (100.0 / abs(american_odds))
    else:
        raise ValueError("American odds cannot be 0.")


def decimal_to_american(decimal_odds: float) -> float:
    """Converts Decimal odds (e.g., 1.91, 2.50) to American odds."""
    if decimal_odds <= 1.0:
        raise ValueError("Decimal odds must be > 1.0.")
    if decimal_odds >= 2.0:
        return (decimal_odds - 1.0) * 100.0
    else:
        return -100.0 / (decimal_odds - 1.0)


def odds_to_implied_prob(decimal_odds: float) -> float:
    """Calculates raw implied probability from decimal odds including vig."""
    return 1.0 / decimal_odds


def devig_multiplicative(implied_probs: list[float]) -> list[float]:
    """
    Multiplicative (Proportional) Devigging.
    Normalizes probabilities so they sum to 1.0.
    """
    total = sum(implied_probs)
    return [p / total for p in implied_probs]


def devig_additive(implied_probs: list[float]) -> list[float]:
    """
    Additive Devigging.
    Subtracts equal portion of overround from each outcome.
    """
    overround = sum(implied_probs) - 1.0
    n = len(implied_probs)
    adjusted = [p - (overround / n) for p in implied_probs]
    total = sum(adjusted)
    return [p / total for p in adjusted]


def devig_power(implied_probs: list[float]) -> list[float]:
    """
    Power Method Devigging.
    Finds exponent k such that sum(p_i ^ k) = 1.0.
    Accurately captures favorite-longshot bias.
    """
    def objective(k):
        return sum([p ** k for p in implied_probs]) - 1.0

    try:
        k_opt = brentq(objective, 0.01, 10.0)
        return [p ** k_opt for p in implied_probs]
    except Exception:
        return devig_multiplicative(implied_probs)


def devig_shin(implied_probs: list[float]) -> tuple[list[float], float]:
    """
    Shin's Method.
    Models market with an insider trading proportion 'z'.
    Returns (fair_probabilities, estimated_z).
    """
    beta = sum(implied_probs)
    n = len(implied_probs)

    def objective(z):
        sum_p = 0.0
        for pi in implied_probs:
            num = np.sqrt(z**2 + 4 * (1 - z) * (pi**2) / beta) - z
            den = 2 * (1 - z)
            sum_p += num / den
        return sum_p - 1.0

    try:
        z_opt = brentq(objective, 1e-6, 0.4)
        fair_probs = []
        for pi in implied_probs:
            num = np.sqrt(z_opt**2 + 4 * (1 - z_opt) * (pi**2) / beta) - z_opt
            den = 2 * (1 - z_opt)
            fair_probs.append(num / den)
        return fair_probs, float(z_opt)
    except Exception:
        return devig_multiplicative(implied_probs), 0.0


def devig_market(decimal_odds_list: list[float], method: str = "shin") -> dict:
    """
    Wrapper function for devigging a list of market decimal odds.
    """
    raw_probs = [odds_to_implied_prob(o) for o in decimal_odds_list]
    overround = sum(raw_probs) - 1.0
    vig_percent = overround / sum(raw_probs)

    z_param = None
    if method == "shin":
        fair_probs, z_param = devig_shin(raw_probs)
    elif method == "power":
        fair_probs = devig_power(raw_probs)
    elif method == "additive":
        fair_probs = devig_additive(raw_probs)
    else:
        fair_probs = devig_multiplicative(raw_probs)

    fair_odds = [1.0 / p for p in fair_probs]

    return {
        "raw_probs": raw_probs,
        "fair_probs": fair_probs,
        "fair_odds": fair_odds,
        "overround": overround,
        "vig_percent": vig_percent,
        "method": method,
        "shin_z": z_param
    }

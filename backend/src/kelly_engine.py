"""
Automated Risk & Fractional Kelly Criterion Engine

Calculates optimal position sizing using Fractional Kelly logic:
  f* = (p * b - q) / b = (p * decimal_odds - 1) / (decimal_odds - 1)

Includes:
- Adjustable Fractional Kelly scale (e.g. Quarter Kelly = 0.25)
- Maximum drawdown risk control (dynamic scale reduction)
- Single-event bankroll cap (e.g., max 5% per bet)
- Total portfolio exposure limit
"""

import numpy as np


def full_kelly_fraction(win_prob: float, decimal_odds: float) -> float:
    """
    Calculates raw full Kelly fraction.
    f* = (p * decimal_odds - 1) / (decimal_odds - 1)
    """
    if decimal_odds <= 1.0 or win_prob <= 0.0 or win_prob >= 1.0:
        return 0.0
    
    b = decimal_odds - 1.0
    q = 1.0 - win_prob
    f_star = (win_prob * b - q) / b
    
    return float(np.maximum(0.0, f_star))


def calculate_fractional_kelly(
    win_prob: float,
    decimal_odds: float,
    fraction: float = 0.25,
    max_bet_percent: float = 0.05,
    current_drawdown: float = 0.0,
    max_drawdown_limit: float = 0.20
) -> dict:
    """
    Calculates dynamic fractional Kelly stake with tail-risk drawdown scaling.
    """
    raw_kelly = full_kelly_fraction(win_prob, decimal_odds)
    ev_percent = (win_prob * decimal_odds) - 1.0

    # Drawdown scaling factor: if drawdown approaches limit, scale down fraction linearly
    dd_scale = 1.0
    if current_drawdown > 0:
        dd_ratio = min(current_drawdown / max_drawdown_limit, 1.0)
        dd_scale = max(0.1, 1.0 - 0.8 * dd_ratio)

    effective_fraction = fraction * dd_scale
    scaled_kelly = raw_kelly * effective_fraction

    # Apply single bet cap
    final_stake_fraction = float(np.minimum(scaled_kelly, max_bet_percent))

    return {
        "win_prob": round(win_prob, 4),
        "decimal_odds": round(decimal_odds, 3),
        "ev_percent": round(ev_percent * 100.0, 2),
        "full_kelly_percent": round(raw_kelly * 100.0, 2),
        "fractional_kelly_percent": round(scaled_kelly * 100.0, 2),
        "recommended_stake_percent": round(final_stake_fraction * 100.0, 2),
        "effective_kelly_fraction": round(effective_fraction, 3),
        "drawdown_scale_applied": round(dd_scale, 3)
    }


def optimize_portfolio_stakes(
    bets: list[dict],
    bankroll: float = 10000.0,
    fraction: float = 0.25,
    max_bet_percent: float = 0.05,
    max_total_exposure: float = 0.20,
    current_drawdown: float = 0.0
) -> list[dict]:
    """
    Sizes a portfolio of concurrent bets while enforcing aggregate bankroll exposure cap.
    """
    sized_bets = []
    total_requested_stake = 0.0

    for bet in bets:
        p = bet["win_prob"]
        odds = bet["decimal_odds"]
        res = calculate_fractional_kelly(
            win_prob=p,
            decimal_odds=odds,
            fraction=fraction,
            max_bet_percent=max_bet_percent,
            current_drawdown=current_drawdown
        )
        
        stake_pct = res["recommended_stake_percent"] / 100.0
        stake_dollars = stake_pct * bankroll
        
        bet_info = {**bet, **res, "stake_dollars": round(stake_dollars, 2)}
        sized_bets.append(bet_info)
        total_requested_stake += stake_pct

    # Enforce portfolio exposure constraint
    if total_requested_stake > max_total_exposure and total_requested_stake > 0:
        scale_down = max_total_exposure / total_requested_stake
        for b in sized_bets:
            b["recommended_stake_percent"] = round(b["recommended_stake_percent"] * scale_down, 2)
            b["stake_dollars"] = round(b["stake_dollars"] * scale_down, 2)

    return sized_bets

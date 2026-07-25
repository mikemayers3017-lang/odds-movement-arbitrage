"""
Synthetic Odds Movement & Multi-Bookmaker Tick Generator

Simulates realistic sports betting odds movements over time leading up to event start:
- Sharp Bookmakers (Pinnacle, Circa): Low vig, early to move on sharp money.
- Retail Bookmakers (DraftKings, FanDuel, BetMGM): Higher vig, lag sharp books, public money bias.
- Exogenous Shocks: News events, sharp money drops, market liquidity depletion.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from .devig import devig_market, decimal_to_american


BOOKMAKERS = {
    "Pinnacle": {"type": "sharp", "base_vig": 0.022, "latency_min": 0},
    "Circa": {"type": "sharp", "base_vig": 0.025, "latency_min": 1},
    "DraftKings": {"type": "retail", "base_vig": 0.045, "latency_min": 5},
    "FanDuel": {"type": "retail", "base_vig": 0.048, "latency_min": 7},
    "BetMGM": {"type": "retail", "base_vig": 0.052, "latency_min": 10},
}


def generate_event_ticks(
    event_id: str = "EVT-101",
    sport: str = "NFL",
    home_team: str = "Chiefs",
    away_team: str = "Eagles",
    hours_to_match: float = 24.0,
    interval_minutes: int = 5,
    true_initial_prob: float = 0.55,
    seed: int = 42
) -> pd.DataFrame:
    """
    Generates time-series tick data of odds movements across 5 bookmakers.
    """
    np.random.seed(seed)
    total_steps = int((hours_to_match * 60) / interval_minutes) + 1
    start_time = datetime.now() - timedelta(hours=hours_to_match)
    timestamps = [start_time + timedelta(minutes=i * interval_minutes) for i in range(total_steps)]

    # Generate latent true probability dynamic process (Geometric Brownian Motion + Jump Diffusion)
    # Sharp money jump shocks occur randomly
    dt = interval_minutes / (60 * 24)
    volatility = 0.08  # Annualized equivalent daily volatility scale
    
    # Random sharp shocks (news / sharp bets)
    num_shocks = np.random.randint(2, 6)
    shock_indices = np.random.choice(range(10, total_steps - 5), size=num_shocks, replace=False)
    shocks = np.zeros(total_steps)
    for idx in shock_indices:
        shocks[idx] = np.random.choice([-1, 1]) * np.random.uniform(0.02, 0.06)

    # Simulating true probability drift
    true_probs = np.zeros(total_steps)
    true_probs[0] = true_initial_prob

    for i in range(1, total_steps):
        # Time decay factor: volatility increases as game time approaches (T - t -> 0)
        time_to_close_frac = 1.0 - (i / total_steps)
        dynamic_vol = volatility * (1.0 + 1.5 * np.exp(-3 * time_to_close_frac))
        
        drift = 0.001 * (0.50 - true_probs[i-1])  # Mean reversion to 0.50
        diffusion = dynamic_vol * np.sqrt(dt) * np.random.normal()
        jump = shocks[i]

        new_prob = true_probs[i-1] + drift + diffusion + jump
        true_probs[i] = np.clip(new_prob, 0.05, 0.95)

    records = []

    for step_idx, t_stamp in enumerate(timestamps):
        mins_remaining = (hours_to_match * 60) - (step_idx * interval_minutes)
        true_p_home = true_probs[step_idx]
        true_p_away = 1.0 - true_p_home

        # For each bookmaker, generate offered decimal odds with latency & vig
        for book_name, meta in BOOKMAKERS.items():
            latency_steps = int(meta["latency_min"] / interval_minutes)
            effective_idx = max(0, step_idx - latency_steps)
            
            p_home_perceived = true_probs[effective_idx]
            
            # Soft/retail books add public sentiment noise
            if meta["type"] == "retail":
                public_bias = 0.015 * np.sin(step_idx / 5.0)  # Cyclic public money drift
                p_home_perceived = np.clip(p_home_perceived + public_bias, 0.05, 0.95)

            p_away_perceived = 1.0 - p_home_perceived
            
            # Apply bookmaker margin (vig)
            vig = meta["base_vig"]
            vig_home = p_home_perceived * (1.0 + vig / 2)
            vig_away = p_away_perceived * (1.0 + vig / 2)

            dec_odds_home = round(1.0 / vig_home, 3)
            dec_odds_away = round(1.0 / vig_away, 3)

            amer_odds_home = int(decimal_to_american(dec_odds_home))
            amer_odds_away = int(decimal_to_american(dec_odds_away))

            records.append({
                "timestamp": t_stamp,
                "event_id": event_id,
                "sport": sport,
                "home_team": home_team,
                "away_team": away_team,
                "minutes_to_start": mins_remaining,
                "bookmaker": book_name,
                "book_type": meta["type"],
                "home_dec_odds": dec_odds_home,
                "away_dec_odds": dec_odds_away,
                "home_amer_odds": amer_odds_home,
                "away_amer_odds": amer_odds_away,
                "implied_prob_home": round(1.0 / dec_odds_home, 4),
                "implied_prob_away": round(1.0 / dec_odds_away, 4),
                "true_prob_home": round(true_p_home, 4),
                "sharp_shock_active": bool(abs(shocks[step_idx]) > 0)
            })

    df = pd.DataFrame(records)
    return df


def generate_market_dataset(num_events: int = 10, seed: int = 42) -> pd.DataFrame:
    """Generates a dataset of multiple events for model training & backtesting."""
    teams = [
        ("Chiefs", "Eagles"), ("49ers", "Ravens"), ("Bills", "Bengals"),
        ("Lakers", "Celtics"), ("Warriors", "Nuggets"), ("Bucks", "Suns"),
        ("Yankees", "Dodgers"), ("Astros", "Braves"), ("Real Madrid", "Man City")
    ]
    
    dfs = []
    for i in range(num_events):
        home, away = teams[i % len(teams)]
        event_id = f"EVT-{200 + i}"
        init_prob = np.random.uniform(0.40, 0.65)
        df_evt = generate_event_ticks(
            event_id=event_id,
            home_team=home,
            away_team=away,
            true_initial_prob=init_prob,
            seed=seed + i * 7
        )
        dfs.append(df_evt)
        
    return pd.concat(dfs, ignore_index=True)

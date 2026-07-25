"""
Feature Engineering Engine for Market Movement & CLV Prediction

Extracts high-signal features from multi-bookmaker tick feeds:
1. Line movement velocity & acceleration
2. Bookmaker consensus divergence (Sharp vs. Soft)
3. Sharp vs. Public money indicators
4. Real-time Cross-Book Arbitrage & Positive Expected Value (+EV) signals
5. GARCH dynamic variance features
"""

import numpy as np
import pandas as pd
from .volatility import compute_event_volatility_features


def engineer_market_features(df_ticks: pd.DataFrame) -> pd.DataFrame:
    """
    Transforms multi-bookmaker tick data into feature matrices per event and timestamp.
    """
    pivoted_probs = df_ticks.pivot_table(
        index=["event_id", "timestamp", "minutes_to_start"],
        columns="bookmaker",
        values="implied_prob_home"
    ).reset_index()

    pivoted_odds_home = df_ticks.pivot_table(
        index=["event_id", "timestamp", "minutes_to_start"],
        columns="bookmaker",
        values="home_dec_odds"
    ).reset_index()

    pivoted_odds_away = df_ticks.pivot_table(
        index=["event_id", "timestamp", "minutes_to_start"],
        columns="bookmaker",
        values="away_dec_odds"
    ).reset_index()

    features_list = []

    for event_id, group in df_ticks.groupby("event_id"):
        group = group.sort_values("minutes_to_start", ascending=False)
        
        # Extract Sharp vs Soft bookmaker prob series
        sharp_books = ["Pinnacle", "Circa"]
        soft_books = ["DraftKings", "FanDuel", "BetMGM"]

        # Compute sharp consensus implied prob
        sharp_probs = group[group["bookmaker"].isin(sharp_books)].groupby("timestamp")["implied_prob_home"].mean()
        soft_probs = group[group["bookmaker"].isin(soft_books)].groupby("timestamp")["implied_prob_home"].mean()

        event_features = group[group["bookmaker"] == "Pinnacle"].copy().sort_values("timestamp")
        event_features["sharp_consensus_prob"] = event_features["timestamp"].map(sharp_probs)
        event_features["soft_consensus_prob"] = event_features["timestamp"].map(soft_probs)
        
        # 1. Consensus Divergence (Soft - Sharp)
        event_features["consensus_divergence"] = event_features["soft_consensus_prob"] - event_features["sharp_consensus_prob"]

        # 2. Line Movement Velocity (5m, 15m, 60m)
        event_features["prob_change_5m"] = event_features["sharp_consensus_prob"].diff(1)
        event_features["prob_change_15m"] = event_features["sharp_consensus_prob"].diff(3)
        event_features["prob_change_60m"] = event_features["sharp_consensus_prob"].diff(12)

        # 3. Line Movement Acceleration
        event_features["prob_acceleration"] = event_features["prob_change_5m"].diff(1)

        # 4. Sharp Money Indicator (Sudden large jump in sharp book prob)
        event_features["sharp_money_signal"] = (event_features["prob_change_5m"].abs() > 0.015).astype(int)

        # 5. Time-to-Expiry feature
        event_features["time_decay_factor"] = 1.0 / np.sqrt(np.maximum(event_features["minutes_to_start"], 1.0))

        # 6. GARCH Volatility Features
        vol_df = compute_event_volatility_features(group, bookmaker="Pinnacle")
        vol_map = vol_df.set_index("timestamp")["garch_cond_vol"].to_dict()
        cluster_map = vol_df.set_index("timestamp")["volatility_cluster_ratio"].to_dict()

        event_features["garch_cond_vol"] = event_features["timestamp"].map(vol_map).fillna(0.01)
        event_features["volatility_cluster_ratio"] = event_features["timestamp"].map(cluster_map).fillna(1.0)

        # 7. Cross-Book Arbitrage & EV scanning across bookmaker matrix
        # Find best available home & away odds at each timestamp
        best_home_odds = group.groupby("timestamp")["home_dec_odds"].max()
        best_away_odds = group.groupby("timestamp")["away_dec_odds"].max()

        best_home_book = group.loc[group.groupby("timestamp")["home_dec_odds"].idxmax()].set_index("timestamp")["bookmaker"]
        best_away_book = group.loc[group.groupby("timestamp")["away_dec_odds"].idxmax()].set_index("timestamp")["bookmaker"]

        event_features["best_home_odds"] = event_features["timestamp"].map(best_home_odds)
        event_features["best_away_odds"] = event_features["timestamp"].map(best_away_odds)
        event_features["best_home_book"] = event_features["timestamp"].map(best_home_book)
        event_features["best_away_book"] = event_features["timestamp"].map(best_away_book)

        # Arbitrage Margin = 1.0 - (1/Odds_Home + 1/Odds_Away)
        # If > 0, risk-free arbitrage exists!
        event_features["arb_margin"] = 1.0 - (1.0 / event_features["best_home_odds"] + 1.0 / event_features["best_away_odds"])
        event_features["is_arbitrage"] = (event_features["arb_margin"] > 0.0).astype(int)

        # Target variable for ML modeling: Closing Line Value (CLV) movement direction
        # Target = Sharp Prob at start time (minutes_to_start == 0) - Current Sharp Prob
        closing_prob = event_features.iloc[-1]["sharp_consensus_prob"]
        event_features["clv_target_prob"] = closing_prob
        event_features["clv_drift"] = closing_prob - event_features["sharp_consensus_prob"]
        event_features["target_line_moves_up"] = (event_features["clv_drift"] > 0.005).astype(int)

        features_list.append(event_features)

    df_featured = pd.concat(features_list, ignore_index=True).fillna(0.0)
    return df_featured

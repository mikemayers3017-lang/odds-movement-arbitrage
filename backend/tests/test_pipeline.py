"""
Unit Tests for Odds Movement & Arbitrage Prediction Pipeline
"""

import pytest
import numpy as np
import pandas as pd

from src.devig import (
    american_to_decimal,
    decimal_to_american,
    devig_multiplicative,
    devig_shin,
    devig_power
)
from src.data_generator import generate_event_ticks, generate_market_dataset
from src.volatility import fit_garch_model, calculate_log_returns
from src.feature_engineering import engineer_market_features
from src.predictor import MarketMovementPredictor
from src.kelly_engine import full_kelly_fraction, calculate_fractional_kelly
from src.backtester import BacktestingEngine, run_monte_carlo_simulations


def test_odds_conversions():
    assert american_to_decimal(-110) == pytest.approx(1.909, rel=1e-2)
    assert american_to_decimal(+150) == pytest.approx(2.500, rel=1e-2)
    assert decimal_to_american(2.50) == pytest.approx(150.0, abs=0.1)
    assert decimal_to_american(1.909) == pytest.approx(-110.0, abs=1.0)


def test_devigging():
    # Odds: 1.91 and 1.91 (Vig = 4.7%)
    probs = [1.0 / 1.91, 1.0 / 1.91]
    
    fair_mult = devig_multiplicative(probs)
    assert sum(fair_mult) == pytest.approx(1.0, abs=1e-5)
    assert fair_mult[0] == pytest.approx(0.50, abs=1e-3)

    fair_shin, z = devig_shin(probs)
    assert sum(fair_shin) == pytest.approx(1.0, abs=1e-5)

    fair_power = devig_power(probs)
    assert sum(fair_power) == pytest.approx(1.0, abs=1e-5)


def test_data_generation():
    df = generate_event_ticks("EVT-TEST", hours_to_match=2.0, interval_minutes=5)
    assert len(df) > 0
    assert "bookmaker" in df.columns
    assert set(df["bookmaker"].unique()) == {"Pinnacle", "Circa", "DraftKings", "FanDuel", "BetMGM"}


def test_kelly_engine():
    # 55% win prob at 2.0 odds -> full Kelly = 10%
    full_k = full_kelly_fraction(0.55, 2.0)
    assert full_k == pytest.approx(0.10, abs=1e-3)

    res = calculate_fractional_kelly(0.55, 2.0, fraction=0.25)
    # Quarter Kelly = 2.5%
    assert res["recommended_stake_percent"] == pytest.approx(2.5, abs=1e-2)


def test_feature_engineering_and_predictor():
    df_raw = generate_market_dataset(num_events=3, seed=123)
    df_feat = engineer_market_features(df_raw)

    assert "consensus_divergence" in df_feat.columns
    assert "garch_cond_vol" in df_feat.columns
    assert "arb_margin" in df_feat.columns

    predictor = MarketMovementPredictor(model_type="xgboost")
    metrics = predictor.train_chronological(df_feat, train_ratio=0.6)

    assert "accuracy" in metrics
    assert metrics["train_samples"] > 0

    preds = predictor.predict_clv_edge(df_feat)
    assert "expected_clv_prob" in preds.columns
    assert "home_ev_percent" in preds.columns


def test_backtester():
    df_raw = generate_market_dataset(num_events=4, seed=456)
    df_feat = engineer_market_features(df_raw)
    predictor = MarketMovementPredictor(model_type="xgboost")
    predictor.train_chronological(df_feat, train_ratio=0.5)
    preds = predictor.predict_clv_edge(df_feat)

    backtester = BacktestingEngine(initial_bankroll=10000.0)
    res = backtester.run_backtest(preds)

    assert "final_bankroll" in res
    assert "equity_curve" in res
    assert len(res["equity_curve"]) >= 1

    mc_res = run_monte_carlo_simulations(num_trials=20, bets_per_trial=10)
    assert "median_final_bankroll" in mc_res

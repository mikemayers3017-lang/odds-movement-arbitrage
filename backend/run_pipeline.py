"""
Standalone CLI Demo & Runner for Dynamic Odds Movement & Arbitrage Prediction Pipeline
"""

import sys
import os
import json
from pprint import pprint

# Ensure src module can be imported directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data_generator import generate_market_dataset
from src.feature_engineering import engineer_market_features
from src.predictor import MarketMovementPredictor
from src.kelly_engine import calculate_fractional_kelly
from src.backtester import BacktestingEngine, run_monte_carlo_simulations
from src.devig import devig_market

# Force unbuffered output so print statements flush immediately to terminal
try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

def main():
    print("=" * 80, flush=True)
    print(" DYNAMIC ODDS MOVEMENT & ARBITRAGE PREDICTION PIPELINE", flush=True)
    print(" Financial & Sports Betting Analytics | Time-Series & Volatility Modeling", flush=True)
    print("=" * 80, flush=True)

    print("\n[Step 1/5] Ingesting & Generating Multi-Bookmaker Tick Data...")
    df_raw = generate_market_dataset(num_events=10, seed=42)
    print(f" -> Generated {len(df_raw)} tick records across {df_raw['event_id'].nunique()} events.")
    print(f" -> Bookmakers: {df_raw['bookmaker'].unique().tolist()}")

    print("\n[Step 2/5] Running Devigging & Feature Engineering (GARCH Volatility, Line Velocity, Consensus Divergence)...")
    df_featured = engineer_market_features(df_raw)
    print(f" -> Feature Matrix Shape: {df_featured.shape}")
    print(f" -> Arbitrage Opportunities Detected: {df_featured['is_arbitrage'].sum()} ticks.")

    print("\n[Step 3/5] Training Ensemble CLV Movement Predictor (XGBoost / Gradient Boosting)...")
    predictor = MarketMovementPredictor(model_type="xgboost")
    metrics = predictor.train_chronological(df_featured, train_ratio=0.7)
    
    print(" -> Train/Test Chronological Split Performance Metrics:")
    print(f"    * Accuracy: {metrics['accuracy']:.4f}")
    print(f"    * ROC-AUC:  {metrics['roc_auc']:.4f}")
    print(f"    * Log Loss: {metrics['log_loss']:.4f}")
    print(" -> Top 5 Feature Importances:")
    for k, v in list(metrics.get("feature_importances", {}).items())[:5]:
        print(f"    * {k:25s}: {v:.4f}")

    df_predicted = predictor.predict_clv_edge(df_featured)

    print("\n[Step 4/5] Executing Dynamic Fractional Kelly Backtest Harness...")
    backtester = BacktestingEngine(initial_bankroll=10000.0, kelly_fraction=0.25)
    results = backtester.run_backtest(df_predicted)

    print(" -> Backtest Results Summary:")
    print(f"    * Initial Bankroll:      ${results['initial_bankroll']:,.2f}")
    print(f"    * Final Bankroll:        ${results['final_bankroll']:,.2f}")
    print(f"    * Total Realized PnL:    ${results['total_pnl']:,.2f} ({results['roi_percent']:+.2f}% ROI)")
    print(f"    * Total Executed Bets:   {results['total_bets']}")
    print(f"    * Win Rate:              {results['win_rate']:.2f}%")
    print(f"    * Closing Line Value Beat Rate: {results['clv_beat_rate']:.2f}%")
    print(f"    * Sharpe Ratio:          {results['sharpe_ratio']:.2f}")
    print(f"    * Sortino Ratio:         {results['sortino_ratio']:.2f}")
    print(f"    * Max Drawdown:          {results['max_drawdown_percent']:.2f}%")

    print("\n[Step 5/5] Running Monte Carlo Risk Simulations (200 trials x 100 bets)...")
    mc_res = run_monte_carlo_simulations(win_rate=0.55, avg_odds=1.95, kelly_fraction=0.25)
    print(f" -> Monte Carlo Median Final Bankroll: ${mc_res['median_final_bankroll']:,.2f}")
    print(f" -> 10th Percentile (Downside):      ${mc_res['p10_equity_curve'][-1]:,.2f}")
    print(f" -> 90th Percentile (Upside):        ${mc_res['p90_equity_curve'][-1]:,.2f}")
    print(f" -> Ruin Risk (<20% Bankroll):       {mc_res['ruin_probability_percent']:.2f}%")

    print("\n" + "=" * 80)
    print(" Pipeline execution successfully completed!")
    print("=" * 80)


if __name__ == "__main__":
    main()

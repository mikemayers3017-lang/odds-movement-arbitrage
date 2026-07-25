"""
FastAPI Backend Application for Dynamic Odds Movement & Arbitrage Prediction Pipeline

Serves REST endpoints for:
- Executing pipeline simulations
- Serving real-time arbitrage & +EV signals
- Returning GARCH volatility & time-series line movement charts
- Serving backtest performance & Monte Carlo equity curves
- Calculating Kelly stake sizing dynamically
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np

from .data_generator import generate_market_dataset, generate_event_ticks
from .feature_engineering import engineer_market_features
from .predictor import MarketMovementPredictor
from .kelly_engine import calculate_fractional_kelly, optimize_portfolio_stakes
from .backtester import BacktestingEngine, run_monte_carlo_simulations
from .devig import devig_market


app = FastAPI(
    title="Dynamic Odds Movement & Arbitrage Prediction API",
    version="1.0.0"
)

# Enable CORS for frontend Vite app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global in-memory cache for demo performance
CACHE = {
    "featured_df": None,
    "predictor": None,
    "backtest_results": None,
    "last_run_time": None
}


class KellyRequest(BaseModel):
    win_prob: float
    decimal_odds: float
    fraction: float = 0.25
    max_bet_percent: float = 0.05
    current_drawdown: float = 0.0


class MonteCarloRequest(BaseModel):
    win_rate: float = 0.54
    avg_odds: float = 1.95
    kelly_fraction: float = 0.25
    num_trials: int = 200
    bets_per_trial: int = 100
    initial_bankroll: float = 10000.0


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Dynamic Odds Movement & Arbitrage Prediction Pipeline API",
        "version": "1.0.0"
    }


@app.get("/api/pipeline/run")
def run_full_pipeline(num_events: int = 12, seed: int = 42):
    """
    Executes end-to-end pipeline:
    1. Data Ingestion & Tick Generation
    2. Feature Engineering & GARCH Volatility
    3. Model Training & CLV Predictions
    4. Backtesting Strategy Execution
    """
    # 1. Generate dataset
    df_raw = generate_market_dataset(num_events=num_events, seed=seed)

    # 2. Feature Engineering & Volatility
    df_featured = engineer_market_features(df_raw)

    # 3. Train Predictor Model
    predictor = MarketMovementPredictor(model_type="xgboost")
    train_metrics = predictor.train_chronological(df_featured, train_ratio=0.7)
    df_predicted = predictor.predict_clv_edge(df_featured)

    # 4. Backtest Strategy
    backtester = BacktestingEngine(initial_bankroll=10000.0, kelly_fraction=0.25)
    backtest_res = backtester.run_backtest(df_predicted)

    # Cache results
    CACHE["featured_df"] = df_predicted
    CACHE["predictor"] = predictor
    CACHE["backtest_results"] = backtest_res

    # Prepare summary data for UI
    events_summary = []
    for evt_id, group in df_predicted.groupby("event_id"):
        latest = group.sort_values("minutes_to_start", ascending=False).iloc[0]
        events_summary.append({
            "event_id": evt_id,
            "sport": latest["sport"],
            "matchup": f"{latest['home_team']} vs {latest['away_team']}",
            "home_team": latest["home_team"],
            "away_team": latest["away_team"],
            "best_home_odds": latest["best_home_odds"],
            "best_away_odds": latest["best_away_odds"],
            "best_home_book": latest["best_home_book"],
            "best_away_book": latest["best_away_book"],
            "sharp_consensus_prob": round(latest["sharp_consensus_prob"], 4),
            "garch_volatility": round(latest["garch_cond_vol"], 4),
            "arb_margin_pct": round(latest["arb_margin"] * 100, 2),
            "is_arbitrage": bool(latest["is_arbitrage"]),
            "home_ev_pct": round(latest["home_ev_percent"] * 100, 2),
            "away_ev_pct": round(latest["away_ev_percent"] * 100, 2),
            "predicted_prob_line_up": round(latest["predicted_prob_line_up"], 4)
        })

    return {
        "status": "success",
        "dataset_info": {
            "total_events": num_events,
            "total_ticks": len(df_raw),
            "train_samples": train_metrics["train_samples"],
            "test_samples": train_metrics["test_samples"]
        },
        "model_metrics": train_metrics,
        "backtest_summary": {
            "initial_bankroll": backtest_res["initial_bankroll"],
            "final_bankroll": backtest_res["final_bankroll"],
            "total_pnl": backtest_res["total_pnl"],
            "roi_percent": backtest_res["roi_percent"],
            "sharpe_ratio": backtest_res["sharpe_ratio"],
            "sortino_ratio": backtest_res["sortino_ratio"],
            "max_drawdown_percent": backtest_res["max_drawdown_percent"],
            "win_rate": backtest_res["win_rate"],
            "clv_beat_rate": backtest_res["clv_beat_rate"],
            "equity_curve": backtest_res["equity_curve"]
        },
        "events": events_summary
    }


@app.get("/api/events/ticks")
def get_event_ticks(event_id: str = "EVT-200"):
    """
    Returns time-series ticks & GARCH volatility for a specific event for charting.
    """
    if CACHE["featured_df"] is None:
        run_full_pipeline(num_events=5)

    df_evt = CACHE["featured_df"][CACHE["featured_df"]["event_id"] == event_id].sort_values("minutes_to_start", ascending=False)
    if len(df_evt) == 0:
        return {"error": f"Event {event_id} not found."}

    records = []
    for _, row in df_evt.iterrows():
        records.append({
            "timestamp": str(row["timestamp"]),
            "minutes_to_start": int(row["minutes_to_start"]),
            "sharp_consensus_prob": round(row["sharp_consensus_prob"], 4),
            "soft_consensus_prob": round(row["soft_consensus_prob"], 4),
            "garch_cond_vol": round(row["garch_cond_vol"], 5),
            "prob_velocity_5m": round(row["prob_change_5m"], 5),
            "best_home_odds": row["best_home_odds"],
            "best_away_odds": row["best_away_odds"],
            "arb_margin_pct": round(row["arb_margin"] * 100, 2),
            "sharp_money_signal": bool(row["sharp_money_signal"])
        })

    return {
        "event_id": event_id,
        "matchup": f"{df_evt.iloc[0]['home_team']} vs {df_evt.iloc[0]['away_team']}",
        "ticks": records
    }


@app.get("/api/arbitrage/radar")
def get_arbitrage_radar():
    """
    Returns active cross-book arbitrage and high +EV opportunities.
    """
    if CACHE["featured_df"] is None:
        run_full_pipeline(num_events=10)

    df = CACHE["featured_df"]
    # Get latest snapshot per event
    latest_df = df.groupby("event_id").apply(lambda g: g.sort_values("minutes_to_start", ascending=False).iloc[0]).reset_index(drop=True)

    signals = []
    for _, row in latest_df.iterrows():
        is_arb = row["arb_margin"] > 0.0
        best_ev = max(row["home_ev_percent"], row["away_ev_percent"])
        
        if is_arb or best_ev > 0.01:
            side = "home" if row["home_ev_percent"] >= row["away_ev_percent"] else "away"
            team = row["home_team"] if side == "home" else row["away_team"]
            odds = row["best_home_odds"] if side == "home" else row["best_away_odds"]
            book = row["best_home_book"] if side == "home" else row["best_away_book"]
            win_p = row["expected_clv_prob"] if side == "home" else (1.0 - row["expected_clv_prob"])

            kelly_res = calculate_fractional_kelly(win_p, odds, fraction=0.25)

            signals.append({
                "event_id": row["event_id"],
                "matchup": f"{row['home_team']} vs {row['away_team']}",
                "signal_type": "ARBITRAGE" if is_arb else "+EV VALUE",
                "recommended_side": side,
                "team": team,
                "bookmaker": book,
                "offered_decimal_odds": odds,
                "arb_margin_pct": round(row["arb_margin"] * 100, 2),
                "expected_ev_pct": round(best_ev * 100, 2),
                "predicted_win_prob": round(win_p, 4),
                "recommended_stake_pct": kelly_res["recommended_stake_percent"]
            })

    return {"active_signals": signals}


@app.post("/api/kelly/calculate")
def post_kelly_calculate(req: KellyRequest):
    """
    Calculates dynamic fractional Kelly stake.
    """
    return calculate_fractional_kelly(
        win_prob=req.win_prob,
        decimal_odds=req.decimal_odds,
        fraction=req.fraction,
        max_bet_percent=req.max_bet_percent,
        current_drawdown=req.current_drawdown
    )


@app.post("/api/monte-carlo/simulate")
def post_monte_carlo_simulate(req: MonteCarloRequest):
    """
    Runs Monte Carlo simulation over parameters.
    """
    return run_monte_carlo_simulations(
        win_rate=req.win_rate,
        avg_odds=req.avg_odds,
        kelly_fraction=req.kelly_fraction,
        num_trials=req.num_trials,
        bets_per_trial=req.bets_per_trial,
        initial_bankroll=req.initial_bankroll
    )


@app.get("/api/devig/calculate")
def get_devig_calculate(
    odds_home: float = Query(1.91),
    odds_away: float = Query(1.95),
    method: str = Query("shin")
):
    """
    Devigs decimal odds to compute fair probabilities and bookmaker overround.
    """
    res = devig_market([odds_home, odds_away], method=method)
    return res

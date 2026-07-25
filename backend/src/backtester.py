"""
Historical Backtester & Monte Carlo Simulation Engine

Simulates betting strategies over historical odds feeds with:
- Realistic execution slippage & market impact
- Dynamic Fractional Kelly sizing
- Metrics: Sharpe, Sortino, Max Drawdown, EV%, Realized ROI%, CLV Beat Rate%
- Monte Carlo bankroll distribution simulation
"""

import numpy as np
import pandas as pd
from .kelly_engine import calculate_fractional_kelly


class BacktestingEngine:
    """
    Backtesting engine for arbitrage and +EV odds movement strategies.
    """

    def __init__(
        self,
        initial_bankroll: float = 10000.0,
        kelly_fraction: float = 0.25,
        max_bet_percent: float = 0.05,
        min_ev_threshold: float = 0.015,
        slippage_percent: float = 0.005
    ):
        self.initial_bankroll = initial_bankroll
        self.kelly_fraction = kelly_fraction
        self.max_bet_percent = max_bet_percent
        self.min_ev_threshold = min_ev_threshold
        self.slippage_percent = slippage_percent

    def run_backtest(self, df_featured_predictions: pd.DataFrame) -> dict:
        """
        Executes backtest over historical predictions.
        """
        bankroll = self.initial_bankroll
        peak_bankroll = bankroll
        max_drawdown = 0.0

        equity_curve = [bankroll]
        trade_log = []

        # Filter signals with +EV > min_ev_threshold
        home_signals = df_featured_predictions[df_featured_predictions["home_ev_percent"] >= self.min_ev_threshold].copy()
        home_signals["side"] = "home"
        home_signals["odds_offered"] = home_signals["best_home_odds"]
        home_signals["model_win_prob"] = home_signals["expected_clv_prob"]
        home_signals["ev_pct"] = home_signals["home_ev_percent"]
        home_signals["bookmaker"] = home_signals["best_home_book"]

        away_signals = df_featured_predictions[df_featured_predictions["away_ev_percent"] >= self.min_ev_threshold].copy()
        away_signals["side"] = "away"
        away_signals["odds_offered"] = away_signals["best_away_odds"]
        away_signals["model_win_prob"] = 1.0 - away_signals["expected_clv_prob"]
        away_signals["ev_pct"] = away_signals["away_ev_percent"]
        away_signals["bookmaker"] = away_signals["best_away_book"]

        all_signals = pd.concat([home_signals, away_signals]).sort_values("timestamp")

        # Group by event_id to avoid multiple bets per event in simulation
        grouped_events = all_signals.groupby("event_id")

        for event_id, event_group in grouped_events:
            best_sig = event_group.sort_values("ev_pct", ascending=False).iloc[0]

            # True outcome simulation based on final true_prob
            true_p = best_sig["true_prob_home"] if best_sig["side"] == "home" else (1.0 - best_sig["true_prob_home"])
            actual_win = (np.random.rand() < true_p)

            # Apply execution slippage to decimal odds
            executed_odds = best_sig["odds_offered"] * (1.0 - self.slippage_percent)

            # Calculate stake via Kelly
            current_dd = (peak_bankroll - bankroll) / peak_bankroll if peak_bankroll > 0 else 0.0
            kelly_res = calculate_fractional_kelly(
                win_prob=best_sig["model_win_prob"],
                decimal_odds=executed_odds,
                fraction=self.kelly_fraction,
                max_bet_percent=self.max_bet_percent,
                current_drawdown=current_dd
            )

            stake_pct = kelly_res["recommended_stake_percent"] / 100.0
            stake_dollars = stake_pct * bankroll

            if stake_dollars < 1.0:
                continue

            # Outcome PnL
            if actual_win:
                pnl = stake_dollars * (executed_odds - 1.0)
            else:
                pnl = -stake_dollars

            bankroll += pnl
            peak_bankroll = max(peak_bankroll, bankroll)
            
            dd = (peak_bankroll - bankroll) / peak_bankroll
            max_drawdown = max(max_drawdown, dd)

            equity_curve.append(bankroll)

            # CLV beat calculation: executed odds vs closing sharp odds
            closing_sharp_prob = best_sig["clv_target_prob"] if best_sig["side"] == "home" else (1.0 - best_sig["clv_target_prob"])
            closing_sharp_odds = 1.0 / closing_sharp_prob
            beat_clv = executed_odds > closing_sharp_odds

            trade_log.append({
                "timestamp": str(best_sig["timestamp"]),
                "event_id": event_id,
                "team": best_sig["home_team"] if best_sig["side"] == "home" else best_sig["away_team"],
                "side": best_sig["side"],
                "bookmaker": best_sig["bookmaker"],
                "executed_odds": round(executed_odds, 3),
                "model_ev_pct": round(best_sig["ev_pct"] * 100, 2),
                "stake_dollars": round(stake_dollars, 2),
                "win": actual_win,
                "pnl": round(pnl, 2),
                "bankroll_after": round(bankroll, 2),
                "beat_clv": beat_clv
            })

        # Calculate metrics
        returns = np.diff(equity_curve) / equity_curve[:-1] if len(equity_curve) > 1 else np.array([0.0])
        mean_ret = np.mean(returns) if len(returns) > 0 else 0.0
        std_ret = np.std(returns) if len(returns) > 0 else 1.0

        sharpe_ratio = (mean_ret / std_ret * np.sqrt(252)) if std_ret > 0 else 0.0
        
        downside_std = np.std(returns[returns < 0]) if len(returns[returns < 0]) > 0 else 1.0
        sortino_ratio = (mean_ret / downside_std * np.sqrt(252)) if downside_std > 0 else 0.0

        total_bets = len(trade_log)
        wins = sum(1 for t in trade_log if t["win"])
        win_rate = (wins / total_bets) if total_bets > 0 else 0.0
        clv_beat_rate = (sum(1 for t in trade_log if t["beat_clv"]) / total_bets) if total_bets > 0 else 0.0
        total_pnl = bankroll - self.initial_bankroll
        roi_percent = (total_pnl / self.initial_bankroll) * 100.0

        return {
            "initial_bankroll": self.initial_bankroll,
            "final_bankroll": round(bankroll, 2),
            "total_pnl": round(total_pnl, 2),
            "roi_percent": round(roi_percent, 2),
            "total_bets": total_bets,
            "win_rate": round(win_rate * 100, 2),
            "clv_beat_rate": round(clv_beat_rate * 100, 2),
            "max_drawdown_percent": round(max_drawdown * 100, 2),
            "sharpe_ratio": round(sharpe_ratio, 2),
            "sortino_ratio": round(sortino_ratio, 2),
            "equity_curve": [round(x, 2) for x in equity_curve],
            "trade_log": trade_log
        }


def run_monte_carlo_simulations(
    win_rate: float = 0.54,
    avg_odds: float = 1.95,
    kelly_fraction: float = 0.25,
    num_trials: int = 200,
    bets_per_trial: int = 100,
    initial_bankroll: float = 10000.0
) -> dict:
    """
    Runs Monte Carlo simulations of bankroll equity paths over multiple trials.
    """
    np.random.seed(42)
    final_bankrolls = []
    percentile_curves = {10: [], 50: [], 90: []}
    
    trials_curves = np.zeros((num_trials, bets_per_trial + 1))
    trials_curves[:, 0] = initial_bankroll

    for t in range(num_trials):
        b = initial_bankroll
        for bet_idx in range(bets_per_trial):
            res = calculate_fractional_kelly(win_rate, avg_odds, fraction=kelly_fraction)
            stake = (res["recommended_stake_percent"] / 100.0) * b
            
            if np.random.rand() < win_rate:
                b += stake * (avg_odds - 1.0)
            else:
                b -= stake
            
            trials_curves[t, bet_idx + 1] = max(0.0, b)

        final_bankrolls.append(trials_curves[t, -1])

    # Compute 10th, 50th, 90th percentiles per bet step
    p10 = np.percentile(trials_curves, 10, axis=0)
    p50 = np.percentile(trials_curves, 50, axis=0)
    p90 = np.percentile(trials_curves, 90, axis=0)

    return {
        "num_trials": num_trials,
        "bets_per_trial": bets_per_trial,
        "mean_final_bankroll": round(float(np.mean(final_bankrolls)), 2),
        "median_final_bankroll": round(float(np.median(final_bankrolls)), 2),
        "p10_equity_curve": [round(float(x), 2) for x in p10],
        "p50_equity_curve": [round(float(x), 2) for x in p50],
        "p90_equity_curve": [round(float(x), 2) for x in p90],
        "ruin_probability_percent": round(float(np.mean(np.array(final_bankrolls) < (initial_bankroll * 0.2)) * 100), 2)
    }

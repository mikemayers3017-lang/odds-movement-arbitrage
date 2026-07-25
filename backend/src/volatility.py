"""
Time-Series & Volatility Modeling Module (GARCH & Dynamic Variance)

Fits GARCH(1,1) / ARMA-GARCH models to odds return series to capture volatility clusters
and dynamic variance as time-to-event approaches 0.
"""

import numpy as np
import pandas as pd
from arch import arch_model


def calculate_log_returns(prob_series: pd.Series) -> pd.Series:
    """Calculates log returns of implied probabilities: ln(p_t / p_{t-1})."""
    log_ret = np.log(prob_series / prob_series.shift(1))
    return log_ret.fillna(0.0)


def fit_garch_model(returns: pd.Series, p: int = 1, q: int = 1) -> dict:
    """
    Fits GARCH(p, q) model using arch_model library.
    Falls back to exponential rolling volatility if GARCH fit fails.
    """
    clean_returns = returns.replace([np.inf, -np.inf], np.nan).fillna(0.0) * 100.0
    
    if len(clean_returns) < 15 or clean_returns.std() < 1e-6:
        # Fallback to rolling volatility scale
        roll_vol = clean_returns.rolling(window=5, min_periods=1).std().fillna(0.1)
        return {
            "model_fitted": False,
            "conditional_volatility": roll_vol / 100.0,
            "params": {"omega": 0.0, "alpha": 0.05, "beta": 0.90},
            "persistence": 0.95
        }

    try:
        am = arch_model(clean_returns, vol="Garch", p=p, q=q, rescale=False)
        res = am.fit(disp="off", show_warning=False)

        cond_vol = res.conditional_volatility / 100.0
        params = res.params.to_dict()
        
        alpha_val = params.get("alpha[1]", 0.05)
        beta_val = params.get("beta[1]", 0.90)
        persistence = alpha_val + beta_val

        return {
            "model_fitted": True,
            "conditional_volatility": cond_vol,
            "params": params,
            "persistence": float(persistence),
            "summary": str(res.summary())
        }
    except Exception:
        # Graceful fallback to exponential weighted volatility estimator
        ewma_vol = clean_returns.ewm(span=10).std().fillna(0.1) / 100.0
        return {
            "model_fitted": False,
            "conditional_volatility": ewma_vol,
            "params": {"omega": 0.0, "alpha": 0.05, "beta": 0.90},
            "persistence": 0.95
        }


def compute_event_volatility_features(df_event: pd.DataFrame, bookmaker: str = "Pinnacle") -> pd.DataFrame:
    """
    Computes GARCH conditional volatility and rolling variance features for an event tick DataFrame.
    """
    df_book = df_event[df_event["bookmaker"] == bookmaker].sort_values("minutes_to_start", ascending=False).copy()
    
    returns = calculate_log_returns(df_book["implied_prob_home"])
    garch_res = fit_garch_model(returns)
    
    df_book["garch_cond_vol"] = garch_res["conditional_volatility"]
    df_book["rolling_vol_5m"] = returns.rolling(window=3, min_periods=1).std().fillna(0.0)
    df_book["rolling_vol_30m"] = returns.rolling(window=6, min_periods=1).std().fillna(0.0)
    
    # Volatility Cluster ratio (short-term vol / long-term vol)
    df_book["volatility_cluster_ratio"] = (df_book["rolling_vol_5m"] + 1e-6) / (df_book["rolling_vol_30m"] + 1e-6)
    
    return df_book

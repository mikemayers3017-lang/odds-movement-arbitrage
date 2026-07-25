"""
Ensemble Market Movement & Closing Line Value (CLV) Predictor

Trains Gradient Boosting (XGBoost / LightGBM / Scikit-Learn) ensemble models
on time-series line movement features to predict future line drift and +EV opportunities.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import roc_auc_score, log_loss, accuracy_score, precision_score, recall_score
try:
    import xgboost as xgb
    # Test if libomp dynamic C++ library loads properly
    _test_cls = xgb.XGBClassifier()
    HAS_XGB = True
except Exception:
    HAS_XGB = False


FEATURE_COLS = [
    "minutes_to_start",
    "consensus_divergence",
    "prob_change_5m",
    "prob_change_15m",
    "prob_change_60m",
    "prob_acceleration",
    "sharp_money_signal",
    "time_decay_factor",
    "garch_cond_vol",
    "volatility_cluster_ratio",
    "arb_margin"
]


class MarketMovementPredictor:
    """
    ML Predictor for forecasting odds movement direction and closing line drift.
    """

    def __init__(self, model_type: str = "xgboost"):
        self.model_type = model_type
        self.model = None
        self.feature_names = FEATURE_COLS
        self.is_trained = False

    def _init_model(self):
        if self.model_type == "xgboost" and HAS_XGB:
            self.model = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                eval_metric="logloss"
            )
        else:
            self.model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                random_state=42
            )

    def train_chronological(self, df_featured: pd.DataFrame, train_ratio: float = 0.7) -> dict:
        """
        Trains model using chronological split on event_ids to prevent data leakage.
        """
        self._init_model()

        unique_events = df_featured["event_id"].unique()
        split_idx = int(len(unique_events) * train_ratio)
        
        train_events = unique_events[:split_idx]
        test_events = unique_events[split_idx:]

        train_df = df_featured[df_featured["event_id"].isin(train_events)].dropna(subset=self.feature_names)
        test_df = df_featured[df_featured["event_id"].isin(test_events)].dropna(subset=self.feature_names)

        X_train = train_df[self.feature_names]
        y_train = train_df["target_line_moves_up"]

        X_test = test_df[self.feature_names]
        y_test = test_df["target_line_moves_up"]

        # Fit model
        self.model.fit(X_train, y_train)
        self.is_trained = True

        # Predict probabilities
        y_pred_prob = self.model.predict_proba(X_test)[:, 1]
        y_pred_bin = (y_pred_prob > 0.5).astype(int)

        # Calculate metrics
        metrics = {
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "accuracy": float(accuracy_score(y_test, y_pred_bin)),
            "roc_auc": float(roc_auc_score(y_test, y_pred_prob)) if len(np.unique(y_test)) > 1 else 0.5,
            "log_loss": float(log_loss(y_test, y_pred_prob)),
            "precision": float(precision_score(y_test, y_pred_bin, zero_division=0)),
            "recall": float(recall_score(y_test, y_pred_bin, zero_division=0)),
        }

        # Feature importances
        if hasattr(self.model, "feature_importances_"):
            importances = dict(zip(self.feature_names, self.model.feature_importances_))
            metrics["feature_importances"] = {k: float(v) for k, v in sorted(importances.items(), key=lambda item: item[1], reverse=True)}

        return metrics

    def predict_clv_edge(self, df_current: pd.DataFrame) -> pd.DataFrame:
        """
        Predicts probability of upward line movement and expected Closing Line Value edge.
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before inference.")

        X = df_current[self.feature_names].fillna(0.0)
        prob_up = self.model.predict_proba(X)[:, 1]

        df_res = df_current.copy()
        df_res["predicted_prob_line_up"] = prob_up
        
        # Expected CLV Drift estimation (+EV edge)
        # Expected Prob = Current Sharp Prob + (prob_up - 0.5) * 0.05
        df_res["expected_clv_prob"] = df_res["sharp_consensus_prob"] + (prob_up - 0.5) * 0.05
        df_res["expected_clv_prob"] = np.clip(df_res["expected_clv_prob"], 0.02, 0.98)
        
        # Expected Value (% edge over offered soft odds)
        # EV = (Win_Prob * Decimal_Odds) - 1.0
        df_res["home_ev_percent"] = (df_res["expected_clv_prob"] * df_res["best_home_odds"]) - 1.0
        df_res["away_ev_percent"] = ((1.0 - df_res["expected_clv_prob"]) * df_res["best_away_odds"]) - 1.0

        return df_res

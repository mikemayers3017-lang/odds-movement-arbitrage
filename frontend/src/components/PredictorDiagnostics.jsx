import React from 'react';
import { Cpu, CheckCircle2, BarChart2, HelpCircle } from 'lucide-react';

export default function PredictorDiagnostics({ modelMetrics }) {
  if (!modelMetrics) return null;

  const importances = modelMetrics.feature_importances || {};

  return (
    <div className="space-y-6">
      <div className="glass-panel">
        <div className="panel-header">
          <div className="panel-title">
            <Cpu className="text-indigo-400" size={20} />
            <span>Ensemble XGBoost Market Movement Predictor Diagnostics</span>
          </div>
          <span className="badge badge-ev">Temporal Chronological Validation</span>
        </div>

        <p className="text-sm text-secondary mb-6">
          The ML predictor combines line movement velocity, bookmaker consensus divergence (Sharp vs Soft), GARCH volatility, and time-to-expiry features to forecast Closing Line Value (CLV) drift.
        </p>

        <div className="metrics-grid">
          <div className="metric-card">
            <div className="metric-label">Model Accuracy</div>
            <div className="metric-value text-emerald-400">
              {(modelMetrics.accuracy * 100).toFixed(1)}%
            </div>
            <div className="metric-subtext">Binary Movement Direction</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">ROC-AUC Score</div>
            <div className="metric-value text-cyan-400">
              {modelMetrics.roc_auc.toFixed(3)}
            </div>
            <div className="metric-subtext">Discrimination Power</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Log Loss</div>
            <div className="metric-value text-amber-400">
              {modelMetrics.log_loss.toFixed(3)}
            </div>
            <div className="metric-subtext">Probability Calibration</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Precision / Recall</div>
            <div className="metric-value text-purple-400">
              {(modelMetrics.precision * 100).toFixed(0)}% / {(modelMetrics.recall * 100).toFixed(0)}%
            </div>
            <div className="metric-subtext">Positive EV Signal Accuracy</div>
          </div>
        </div>

        <div className="mt-6">
          <h4 className="text-md font-semibold text-white mb-4 flex items-center gap-2">
            <BarChart2 size={18} className="text-cyan-400" />
            <span>XGBoost Feature Importance Rankings</span>
          </h4>

          <div className="space-y-3">
            {Object.entries(importances).map(([feat, score], idx) => {
              const maxScore = Math.max(...Object.values(importances));
              const pct = (score / maxScore) * 100;
              return (
                <div key={idx} className="space-y-1">
                  <div className="flex justify-between text-xs font-mono">
                    <span className="text-gray-300 font-semibold">{feat}</span>
                    <span className="text-cyan-400">{(score * 100).toFixed(2)}%</span>
                  </div>
                  <div className="w-full bg-gray-800 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-gradient-to-r from-cyan-500 to-indigo-500 h-2 rounded-full transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

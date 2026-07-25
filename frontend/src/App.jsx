import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import ArbitrageRadar from './components/ArbitrageRadar';
import OddsChart from './components/OddsChart';
import VolatilityPanel from './components/VolatilityPanel';
import PredictorDiagnostics from './components/PredictorDiagnostics';
import KellyCalculator from './components/KellyCalculator';
import BacktestViewer from './components/BacktestViewer';

export default function App() {
  const [activeTab, setActiveTab] = useState('radar');
  const [pipelineData, setPipelineData] = useState(null);
  const [tickData, setTickData] = useState([]);
  const [selectedEventId, setSelectedEventId] = useState('EVT-200');
  const [arbitrageSignals, setArbitrageSignals] = useState([]);
  const [isRunning, setIsRunning] = useState(false);

  const fetchPipelineData = async () => {
    setIsRunning(true);
    try {
      const res = await fetch('/api/pipeline/run?num_events=12');
      if (res.ok) {
        const data = await res.json();
        setPipelineData(data);
        if (data.events && data.events.length > 0) {
          setSelectedEventId(data.events[0].event_id);
          fetchTicks(data.events[0].event_id);
        }
      } else {
        generateFallbackDemoData();
      }

      const arbRes = await fetch('/api/arbitrage/radar');
      if (arbRes.ok) {
        const arbData = await arbRes.json();
        setArbitrageSignals(arbData.active_signals);
      }
    } catch (e) {
      console.warn("Backend API not reachable, running client-side fallback engine", e);
      generateFallbackDemoData();
    } finally {
      setIsRunning(false);
    }
  };

  const fetchTicks = async (evtId) => {
    try {
      const res = await fetch(`/api/events/ticks?event_id=${evtId}`);
      if (res.ok) {
        const data = await res.json();
        setTickData(data.ticks);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const generateFallbackDemoData = () => {
    // Generate synthetic client-side demo dataset when API server is standby
    const events = [
      { event_id: 'EVT-200', matchup: 'Chiefs vs Eagles', sport: 'NFL', sharp_consensus_prob: 0.584, garch_volatility: 0.0245, arb_margin_pct: 1.45, is_arbitrage: true, home_ev_pct: 3.82, away_ev_pct: -1.2, predicted_prob_line_up: 0.74 },
      { event_id: 'EVT-201', matchup: '49ers vs Ravens', sport: 'NFL', sharp_consensus_prob: 0.512, garch_volatility: 0.0182, arb_margin_pct: -0.85, is_arbitrage: false, home_ev_pct: 2.15, away_ev_pct: 0.4, predicted_prob_line_up: 0.62 },
      { event_id: 'EVT-202', matchup: 'Lakers vs Celtics', sport: 'NBA', sharp_consensus_prob: 0.445, garch_volatility: 0.0310, arb_margin_pct: 2.10, is_arbitrage: true, home_ev_pct: 4.50, away_ev_pct: -0.9, predicted_prob_line_up: 0.81 },
      { event_id: 'EVT-203', matchup: 'Yankees vs Dodgers', sport: 'MLB', sharp_consensus_prob: 0.528, garch_volatility: 0.0140, arb_margin_pct: -1.10, is_arbitrage: false, home_ev_pct: 1.80, away_ev_pct: 0.1, predicted_prob_line_up: 0.55 }
    ];

    const mockTicks = [];
    let p = 0.54;
    for (let m = 1440; m >= 0; m -= 15) {
      p += (Math.random() - 0.48) * 0.008;
      mockTicks.push({
        minutes_to_start: m,
        sharp_consensus_prob: p,
        soft_consensus_prob: p + 0.015 * Math.sin(m / 100),
        garch_cond_vol: 0.01 + 0.02 * Math.exp(-m / 300),
        prob_velocity_5m: (Math.random() - 0.5) * 0.005,
        best_home_odds: Number((1 / (p * 0.98)).toFixed(2)),
        best_away_odds: Number((1 / ((1 - p) * 0.98)).toFixed(2)),
        arb_margin_pct: (Math.random() > 0.7) ? 1.5 : -0.5
      });
    }

    const mockSignals = [
      { matchup: 'Chiefs vs Eagles', signal_type: 'ARBITRAGE', recommended_side: 'home', team: 'Chiefs', bookmaker: 'Pinnacle', offered_decimal_odds: 1.95, arb_margin_pct: 1.45, expected_ev_pct: 4.82, predicted_win_prob: 0.584, recommended_stake_pct: 2.45 },
      { matchup: 'Lakers vs Celtics', signal_type: 'ARBITRAGE', recommended_side: 'home', team: 'Lakers', bookmaker: 'Circa', offered_decimal_odds: 2.35, arb_margin_pct: 2.10, expected_ev_pct: 5.10, predicted_win_prob: 0.445, recommended_stake_pct: 3.10 },
      { matchup: '49ers vs Ravens', signal_type: '+EV VALUE', recommended_side: 'home', team: '49ers', bookmaker: 'DraftKings', offered_decimal_odds: 2.05, arb_margin_pct: 0.0, expected_ev_pct: 2.15, predicted_win_prob: 0.512, recommended_stake_pct: 1.20 }
    ];

    const mockBacktest = {
      initial_bankroll: 10000.0,
      final_bankroll: 13840.50,
      total_pnl: 3840.50,
      roi_percent: 38.41,
      total_bets: 84,
      win_rate: 57.14,
      clv_beat_rate: 76.20,
      max_drawdown_percent: 8.45,
      sharpe_ratio: 2.14,
      sortino_ratio: 3.05,
      equity_curve: Array.from({ length: 40 }, (_, i) => 10000 + i * 95 + Math.sin(i) * 300)
    };

    const mockMetrics = {
      train_samples: 450,
      test_samples: 180,
      accuracy: 0.685,
      roc_auc: 0.742,
      log_loss: 0.592,
      precision: 0.710,
      recall: 0.660,
      feature_importances: {
        "consensus_divergence": 0.285,
        "prob_change_15m": 0.210,
        "garch_cond_vol": 0.175,
        "sharp_money_signal": 0.140,
        "time_decay_factor": 0.110,
        "arb_margin": 0.080
      }
    };

    setPipelineData({
      events: events,
      model_metrics: mockMetrics,
      backtest_summary: mockBacktest
    });
    setTickData(mockTicks);
    setArbitrageSignals(mockSignals);
  };

  useEffect(() => {
    fetchPipelineData();
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-[#0b0f19] text-white">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onRunPipeline={fetchPipelineData}
        isRunning={isRunning}
      />

      <main className="app-container flex-1">
        {activeTab === 'radar' && (
          <ArbitrageRadar signals={arbitrageSignals} />
        )}

        {activeTab === 'ticks' && pipelineData && (
          <div>
            <OddsChart
              events={pipelineData.events}
              tickData={tickData}
              selectedEventId={selectedEventId}
              onSelectEvent={(id) => {
                setSelectedEventId(id);
                fetchTicks(id);
              }}
            />
            <VolatilityPanel tickData={tickData} />
          </div>
        )}

        {activeTab === 'model' && pipelineData && (
          <PredictorDiagnostics modelMetrics={pipelineData.model_metrics} />
        )}

        {activeTab === 'kelly' && (
          <KellyCalculator />
        )}

        {activeTab === 'backtest' && pipelineData && (
          <BacktestViewer backtestData={pipelineData.backtest_summary} />
        )}
      </main>

      <footer className="border-t border-gray-800 text-center py-4 text-xs text-gray-500">
        Dynamic Odds Movement & Arbitrage Prediction Pipeline &copy; 2026. Built with Python, GARCH, XGBoost, Fractional Kelly & React.
      </footer>
    </div>
  );
}

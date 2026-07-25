import React, { useState } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';
import { BarChart3, TrendingUp, ShieldAlert, Award, Play } from 'lucide-react';

export default function BacktestViewer({ backtestData, onRunMonteCarlo }) {
  const [mcData, setMcData] = useState(null);
  const [isSimulating, setIsSimulating] = useState(false);

  if (!backtestData) return null;

  const handleSimulateMC = async () => {
    setIsSimulating(true);
    try {
      const res = await fetch('/api/monte-carlo/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          win_rate: backtestData.win_rate / 100.0,
          avg_odds: 1.95,
          kelly_fraction: 0.25,
          num_trials: 200,
          bets_per_trial: 100,
          initial_bankroll: backtestData.initial_bankroll
        })
      });
      const data = await res.json();
      setMcData(data);
    } catch (e) {
      console.error(e);
    } finally {
      setIsSimulating(false);
    }
  };

  // Format equity curve for Recharts
  const equityData = backtestData.equity_curve.map((val, idx) => ({
    betIndex: idx,
    bankroll: val
  }));

  // Format Monte Carlo data if available
  const mcChartData = mcData ? mcData.p50_equity_curve.map((val, idx) => ({
    betStep: idx,
    p10: mcData.p10_equity_curve[idx],
    p50: mcData.p50_equity_curve[idx],
    p90: mcData.p90_equity_curve[idx]
  })) : [];

  return (
    <div className="space-y-6">
      <div className="glass-panel">
        <div className="panel-header">
          <div className="panel-title">
            <BarChart3 className="text-cyan-400" size={20} />
            <span>Historical Strategy Performance & Equity Curve</span>
          </div>
          <span className="badge badge-arb">Slippage-Aware Execution Engine</span>
        </div>

        <div className="metrics-grid">
          <div className="metric-card">
            <div className="metric-label">Initial vs Final Bankroll</div>
            <div className="metric-value text-white font-mono">
              ${backtestData.final_bankroll.toLocaleString()}
            </div>
            <div className="metric-subtext font-semibold">
              Started at ${backtestData.initial_bankroll.toLocaleString()} ({backtestData.roi_percent >= 0 ? '+' : ''}{backtestData.roi_percent.toFixed(2)}% ROI)
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Sharpe / Sortino Ratio</div>
            <div className="metric-value text-emerald-400">
              {backtestData.sharpe_ratio.toFixed(2)} / {backtestData.sortino_ratio.toFixed(2)}
            </div>
            <div className="metric-subtext">Risk-Adjusted Return Profile</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">CLV Beat Rate</div>
            <div className="metric-value text-cyan-400">
              {backtestData.clv_beat_rate.toFixed(1)}%
            </div>
            <div className="metric-subtext">Beat Closing Lines</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Max Peak Drawdown</div>
            <div className="metric-value text-rose-400">
              {backtestData.max_drawdown_percent.toFixed(2)}%
            </div>
            <div className="metric-subtext">Peak-to-Trough Exposure</div>
          </div>
        </div>

        <div className="h-[320px] w-full mt-6">
          <h4 className="text-sm font-semibold text-gray-300 mb-3">Bankroll Equity Curve ($)</h4>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={equityData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="betIndex" stroke="#9ca3af" label={{ value: 'Executed Trade Index', position: 'insideBottom', offset: -10, fill: '#9ca3af' }} />
              <YAxis stroke="#9ca3af" tickFormatter={(v) => `$${v}`} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }} formatter={(v) => [`$${v.toFixed(2)}`, 'Bankroll']} />
              <Line type="monotone" dataKey="bankroll" stroke="#10b981" strokeWidth={2.5} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Monte Carlo Section */}
      <div className="glass-panel">
        <div className="panel-header">
          <div className="panel-title">
            <ShieldAlert className="text-amber-400" size={20} />
            <span>Monte Carlo Tail-Risk & Equity Curve Simulation</span>
          </div>

          <button
            onClick={handleSimulateMC}
            disabled={isSimulating}
            className="btn-primary"
          >
            <Play size={16} />
            <span>{isSimulating ? 'Simulating 200 Trials...' : 'Run Monte Carlo (200 Trials)'}</span>
          </button>
        </div>

        {mcData ? (
          <div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
              <div className="metric-card">
                <div className="metric-label">10th Percentile (Downside)</div>
                <div className="metric-value text-rose-400 font-mono">
                  ${mcData.p10_equity_curve[mcData.p10_equity_curve.length - 1].toLocaleString()}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">50th Percentile (Median)</div>
                <div className="metric-value text-cyan-400 font-mono">
                  ${mcData.median_final_bankroll.toLocaleString()}
                </div>
              </div>
              <div className="metric-card">
                <div className="metric-label">90th Percentile (Upside)</div>
                <div className="metric-value text-emerald-400 font-mono">
                  ${mcData.p90_equity_curve[mcData.p90_equity_curve.length - 1].toLocaleString()}
                </div>
              </div>
            </div>

            <div className="h-[280px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={mcChartData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="betStep" stroke="#9ca3af" label={{ value: 'Bets Placed per Trial', position: 'insideBottom', offset: -10, fill: '#9ca3af' }} />
                  <YAxis stroke="#9ca3af" tickFormatter={(v) => `$${v}`} />
                  <Tooltip contentStyle={{ backgroundColor: '#111827', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }} />
                  <Legend verticalAlign="top" height={36} />
                  <Line type="monotone" dataKey="p90" name="90th Percentile (Bull Case)" stroke="#10b981" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="p50" name="50th Percentile (Median)" stroke="#38bdf8" strokeWidth={2.5} dot={false} />
                  <Line type="monotone" dataKey="p10" name="10th Percentile (Bear Case)" stroke="#f43f5e" strokeWidth={2} strokeDasharray="4 4" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        ) : (
          <p className="text-secondary text-sm">
            Click "Run Monte Carlo" to simulate 200 bankroll trajectory paths across 100 consecutive trades under fractional Kelly execution.
          </p>
        )}
      </div>
    </div>
  );
}

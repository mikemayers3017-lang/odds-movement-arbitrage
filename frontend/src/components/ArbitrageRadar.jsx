import React from 'react';
import { ShieldAlert, TrendingUp, Zap, ExternalLink } from 'lucide-react';

export default function ArbitrageRadar({ signals }) {
  if (!signals || signals.length === 0) {
    return (
      <div className="glass-panel text-center py-12">
        <ShieldAlert className="mx-auto text-muted mb-3" size={36} />
        <h3 className="text-lg font-semibold mb-1">Scanning Market...</h3>
        <p className="text-secondary text-sm">No active arbitrage or +EV signals detected right now. Click "Run Simulation" above to ingest live ticks.</p>
      </div>
    );
  }

  return (
    <div className="glass-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Zap className="text-amber-400" size={20} />
          <span>Live Arbitrage & Positive Expected Value (+EV) Radar</span>
        </div>
        <span className="badge badge-arb">
          {signals.length} Signals Active
        </span>
      </div>

      <div className="data-table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Matchup</th>
              <th>Signal Type</th>
              <th>Side / Pick</th>
              <th>Bookmaker</th>
              <th>Offered Odds</th>
              <th>Model Win Prob</th>
              <th>Arb Margin / EV%</th>
              <th>Recommended Stake</th>
            </tr>
          </thead>
          <tbody>
            {signals.map((sig, idx) => {
              const isArb = sig.signal_type === 'ARBITRAGE';
              return (
                <tr key={idx}>
                  <td className="font-medium text-white">{sig.matchup}</td>
                  <td>
                    <span className={`badge ${isArb ? 'badge-arb' : 'badge-ev'}`}>
                      {sig.signal_type}
                    </span>
                  </td>
                  <td className="font-semibold text-cyan-300 capitalize">
                    {sig.team} ({sig.recommended_side})
                  </td>
                  <td>
                    <span className="badge badge-sharp">{sig.bookmaker}</span>
                  </td>
                  <td className="font-mono font-bold text-emerald-400">
                    {sig.offered_decimal_odds.toFixed(2)}
                  </td>
                  <td className="font-mono">
                    {(sig.predicted_win_prob * 100).toFixed(1)}%
                  </td>
                  <td className="font-mono font-semibold">
                    {isArb ? (
                      <span className="text-emerald-400">+{sig.arb_margin_pct.toFixed(2)}% Arb</span>
                    ) : (
                      <span className="text-cyan-400">+{sig.expected_ev_pct.toFixed(2)}% EV</span>
                    )}
                  </td>
                  <td className="font-mono font-bold text-amber-300">
                    {sig.recommended_stake_pct.toFixed(2)}% Bankroll
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

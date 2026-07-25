import React, { useState, useEffect } from 'react';
import { Calculator, ShieldCheck, DollarSign, TrendingUp, AlertTriangle } from 'lucide-react';

export default function KellyCalculator() {
  const [winProb, setWinProb] = useState(0.55);
  const [decimalOdds, setDecimalOdds] = useState(1.95);
  const [kellyFraction, setKellyFraction] = useState(0.25);
  const [bankroll, setBankroll] = useState(10000);
  const [currentDrawdown, setCurrentDrawdown] = useState(0.0);
  const [result, setResult] = useState(null);

  useEffect(() => {
    // Calculate fractional kelly directly
    const b = decimalOdds - 1.0;
    const q = 1.0 - winProb;
    const fullK = Math.max(0, (winProb * b - q) / b);

    // Drawdown protection factor
    const maxDdLimit = 0.20;
    let ddScale = 1.0;
    if (currentDrawdown > 0) {
      const ratio = Math.min(currentDrawdown / maxDdLimit, 1.0);
      ddScale = Math.max(0.1, 1.0 - 0.8 * ratio);
    }

    const effFraction = kellyFraction * ddScale;
    const scaledK = Math.min(fullK * effFraction, 0.05); // 5% bet cap
    const stakeDollars = scaledK * bankroll;
    const evPct = (winProb * decimalOdds - 1.0) * 100;

    setResult({
      fullKellyPct: fullK * 100,
      scaledKellyPct: scaledK * 100,
      stakeDollars: stakeDollars,
      evPct: evPct,
      ddScale: ddScale
    });
  }, [winProb, decimalOdds, kellyFraction, bankroll, currentDrawdown]);

  return (
    <div className="glass-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Calculator className="text-cyan-400" size={20} />
          <span>Automated Risk & Fractional Kelly Position Sizing Workbench</span>
        </div>
        <span className="badge badge-arb">Tail-Risk Control Module</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="space-y-5">
          <div className="control-group">
            <div className="flex justify-between text-xs font-semibold text-gray-300">
              <span>Model Predicted Win Probability (p):</span>
              <span className="font-mono text-cyan-400">{(winProb * 100).toFixed(1)}%</span>
            </div>
            <input
              type="range"
              min="0.30"
              max="0.80"
              step="0.01"
              value={winProb}
              onChange={(e) => setWinProb(parseFloat(e.target.value))}
              className="slider-input"
            />
          </div>

          <div className="control-group">
            <div className="flex justify-between text-xs font-semibold text-gray-300">
              <span>Offered Bookmaker Decimal Odds (o):</span>
              <span className="font-mono text-emerald-400">{decimalOdds.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min="1.10"
              max="4.00"
              step="0.05"
              value={decimalOdds}
              onChange={(e) => setDecimalOdds(parseFloat(e.target.value))}
              className="slider-input"
            />
          </div>

          <div className="control-group">
            <div className="flex justify-between text-xs font-semibold text-gray-300">
              <span>Fractional Kelly Multiplier (&alpha;):</span>
              <span className="font-mono text-amber-400">{kellyFraction} (Quarter Kelly)</span>
            </div>
            <div className="grid grid-cols-4 gap-2">
              {[0.10, 0.25, 0.50, 1.00].map((frac) => (
                <button
                  key={frac}
                  onClick={() => setKellyFraction(frac)}
                  className={`py-1.5 rounded text-xs font-semibold border ${
                    kellyFraction === frac
                      ? 'bg-cyan-500 text-black border-cyan-400'
                      : 'bg-gray-800 text-gray-300 border-gray-700'
                  }`}
                >
                  {frac === 1.0 ? 'Full (1.0)' : frac === 0.5 ? 'Half (0.5)' : frac === 0.25 ? 'Quarter (0.25)' : '1/10 (0.10)'}
                </button>
              ))}
            </div>
          </div>

          <div className="control-group">
            <div className="flex justify-between text-xs font-semibold text-gray-300">
              <span>Total Bankroll Size ($):</span>
              <span className="font-mono text-white">${bankroll.toLocaleString()}</span>
            </div>
            <input
              type="number"
              value={bankroll}
              onChange={(e) => setBankroll(parseFloat(e.target.value) || 1000)}
              className="control-input"
            />
          </div>

          <div className="control-group">
            <div className="flex justify-between text-xs font-semibold text-gray-300">
              <span>Current Portfolio Drawdown (%):</span>
              <span className="font-mono text-rose-400">{(currentDrawdown * 100).toFixed(1)}%</span>
            </div>
            <input
              type="range"
              min="0.0"
              max="0.25"
              step="0.01"
              value={currentDrawdown}
              onChange={(e) => setCurrentDrawdown(parseFloat(e.target.value))}
              className="slider-input"
            />
          </div>
        </div>

        {result && (
          <div className="flex flex-col justify-between bg-black/40 border border-gray-800 rounded-xl p-6">
            <h4 className="text-md font-semibold text-white mb-4 flex items-center gap-2">
              <ShieldCheck className="text-emerald-400" size={20} />
              <span>Recommended Stake Allocation</span>
            </h4>

            <div className="space-y-4">
              <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                <span className="text-sm text-secondary">Expected Value (EV%):</span>
                <span className={`font-mono text-lg font-bold ${result.evPct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {result.evPct > 0 ? `+${result.evPct.toFixed(2)}%` : `${result.evPct.toFixed(2)}%`}
                </span>
              </div>

              <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                <span className="text-sm text-secondary">Full Kelly Raw Stake:</span>
                <span className="font-mono text-lg font-bold text-gray-300">
                  {result.fullKellyPct.toFixed(2)}%
                </span>
              </div>

              <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                <span className="text-sm text-secondary">Drawdown Protection Scaling:</span>
                <span className="font-mono text-md text-amber-400 font-semibold">
                  {(result.ddScale * 100).toFixed(0)}% scale applied
                </span>
              </div>

              <div className="p-4 rounded-xl bg-gradient-to-r from-cyan-950 to-indigo-950 border border-cyan-700/50">
                <div className="text-xs uppercase tracking-wider text-cyan-300 font-semibold mb-1">
                  Optimal Stake Size
                </div>
                <div className="text-3xl font-extrabold font-mono text-white">
                  ${result.stakeDollars.toFixed(2)}
                </div>
                <div className="text-xs text-cyan-400 mt-1 font-mono">
                  ({result.scaledKellyPct.toFixed(2)}% of total bankroll)
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

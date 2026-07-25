import React, { useState } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ReferenceArea } from 'recharts';
import { LineChart as ChartIcon, AlertCircle } from 'lucide-react';

export default function OddsChart({ events, tickData, selectedEventId, onSelectEvent }) {
  if (!events || events.length === 0) return null;

  const currentEvent = events.find(e => e.event_id === selectedEventId) || events[0];

  return (
    <div className="space-y-6">
      <div className="glass-panel">
        <div className="panel-header">
          <div className="panel-title">
            <ChartIcon className="text-cyan-400" size={20} />
            <span>Time-Series Line Movement & Consensus Divergence</span>
          </div>

          <select
            className="control-input"
            value={selectedEventId}
            onChange={(e) => onSelectEvent(e.target.value)}
          >
            {events.map((evt) => (
              <option key={evt.event_id} value={evt.event_id}>
                {evt.matchup} ({evt.event_id})
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <div className="metric-card">
            <div className="metric-label">Matchup</div>
            <div className="text-lg font-bold text-white truncate">{currentEvent.matchup}</div>
            <div className="metric-subtext">{currentEvent.sport}</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Sharp Implied Prob</div>
            <div className="metric-value text-cyan-400">
              {(currentEvent.sharp_consensus_prob * 100).toFixed(1)}%
            </div>
            <div className="metric-subtext">Pinnacle / Circa Lead Line</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">GARCH Cond. Volatility</div>
            <div className="metric-value text-amber-400">
              {(currentEvent.garch_volatility * 100).toFixed(2)}%
            </div>
            <div className="metric-subtext">Dynamic Variance Cluster</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Cross-Book Arb Margin</div>
            <div className="metric-value text-emerald-400">
              {currentEvent.arb_margin_pct.toFixed(2)}%
            </div>
            <div className="metric-subtext">
              {currentEvent.is_arbitrage ? 'Active Arbitrage Available' : 'No Arbitrage Margin'}
            </div>
          </div>
        </div>

        {tickData && tickData.length > 0 ? (
          <div className="h-[380px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={tickData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis 
                  dataKey="minutes_to_start" 
                  reversed 
                  stroke="#9ca3af"
                  label={{ value: 'Minutes Remaining to Start Time (T-t)', position: 'insideBottom', offset: -10, fill: '#9ca3af' }}
                />
                <YAxis 
                  domain={['auto', 'auto']} 
                  stroke="#9ca3af"
                  tickFormatter={(v) => `${(v * 100).toFixed(1)}%`}
                />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#111827', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                  formatter={(value, name) => [`${(value * 100).toFixed(2)}%`, name]}
                />
                <Legend verticalAlign="top" height={36} />
                <Line 
                  type="monotone" 
                  dataKey="sharp_consensus_prob" 
                  name="Sharp Books (Pinnacle/Circa)" 
                  stroke="#38bdf8" 
                  strokeWidth={2.5} 
                  dot={false} 
                />
                <Line 
                  type="monotone" 
                  dataKey="soft_consensus_prob" 
                  name="Retail Books (DK/FD/MGM)" 
                  stroke="#f59e0b" 
                  strokeWidth={2} 
                  strokeDasharray="4 4"
                  dot={false} 
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="text-center py-12 text-secondary">Loading tick time-series data...</div>
        )}
      </div>
    </div>
  );
}

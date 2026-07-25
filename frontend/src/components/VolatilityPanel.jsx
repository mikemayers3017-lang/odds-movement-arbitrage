import React from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { Activity } from 'lucide-react';

export default function VolatilityPanel({ tickData }) {
  if (!tickData || tickData.length === 0) return null;

  return (
    <div className="glass-panel mt-6">
      <div className="panel-header">
        <div className="panel-title">
          <Activity className="text-amber-400" size={20} />
          <span>GARCH(1,1) Dynamic Variance & Volatility Clustering</span>
        </div>
        <span className="badge badge-sharp">Time-Series GARCH Model</span>
      </div>

      <p className="text-sm text-secondary mb-4">
        As event start time approaches ($T-t \to 0$), sharp money volume spikes create volatility clusters. The GARCH model estimates dynamic variance to adjust model confidence and Kelly position sizes.
      </p>

      <div className="h-[280px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={tickData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
            <defs>
              <linearGradient id="volGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4}/>
                <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
            <XAxis 
              dataKey="minutes_to_start" 
              reversed 
              stroke="#9ca3af"
              label={{ value: 'Minutes Remaining', position: 'insideBottom', offset: -10, fill: '#9ca3af' }}
            />
            <YAxis 
              stroke="#9ca3af"
              tickFormatter={(v) => `${(v * 100).toFixed(2)}%`}
            />
            <Tooltip 
              contentStyle={{ backgroundColor: '#111827', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
              formatter={(value) => [`${(value * 100).toFixed(3)}%`, 'GARCH Volatility']}
            />
            <Area 
              type="monotone" 
              dataKey="garch_cond_vol" 
              stroke="#f59e0b" 
              strokeWidth={2}
              fillOpacity={1} 
              fill="url(#volGradient)" 
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

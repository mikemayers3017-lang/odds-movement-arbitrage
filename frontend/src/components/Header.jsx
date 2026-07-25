import React from 'react';
import { Activity, ShieldAlert, LineChart, Cpu, Calculator, BarChart3, RefreshCw } from 'lucide-react';

export default function Header({ activeTab, setActiveTab, onRunPipeline, isRunning }) {
  const tabs = [
    { id: 'radar', label: 'Arbitrage & EV Radar', icon: ShieldAlert },
    { id: 'ticks', label: 'Odds & GARCH Volatility', icon: LineChart },
    { id: 'model', label: 'XGBoost CLV Model', icon: Cpu },
    { id: 'kelly', label: 'Kelly Risk Engine', icon: Calculator },
    { id: 'backtest', label: 'Backtest & Monte Carlo', icon: BarChart3 },
  ];

  return (
    <header className="header-glass">
      <div className="header-content">
        <div className="brand-title">
          <Activity className="w-6 h-6 text-cyan-400" />
          <span>OddsMovement AI</span>
          <span className="text-xs px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
            Pipeline v1.0
          </span>
        </div>

        <nav className="tab-nav">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`tab-btn ${isActive ? 'active' : ''}`}
              >
                <Icon size={16} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>

        <button
          onClick={onRunPipeline}
          disabled={isRunning}
          className="btn-primary"
        >
          <RefreshCw size={16} className={isRunning ? 'animate-spin' : ''} />
          <span>{isRunning ? 'Running Pipeline...' : 'Run Simulation'}</span>
        </button>
      </div>
    </header>
  );
}

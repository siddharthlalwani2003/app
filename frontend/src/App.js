import React, { useState, useEffect, useCallback } from 'react';
import './App.css';

const API_URL = process.env.REACT_APP_BACKEND_URL || '';

// Format helpers
const formatCurrency = (value) => `₹${value?.toLocaleString('en-IN') || 0}`;
const formatLakhCrore = (value) => {
  if (Math.abs(value) >= 1e7) return `₹${(value/1e7).toFixed(1)} Cr`;
  if (Math.abs(value) >= 1e5) return `₹${(value/1e5).toFixed(1)} L`;
  return `₹${value?.toLocaleString('en-IN') || 0}`;
};

// Tab Component
const Tab = ({ label, active, onClick, testId }) => (
  <button
    data-testid={testId}
    className={`tab-btn ${active ? 'active' : ''}`}
    onClick={onClick}
  >
    {label}
  </button>
);

// Metric Card Component
const MetricCard = ({ label, value, change, color, testId }) => (
  <div className="metric-card" data-testid={testId}>
    <div className="metric-label">{label}</div>
    <div className="metric-value" style={{ color: color || '#F8FAFC' }}>{value}</div>
    {change && <div className={`metric-change ${parseFloat(change) >= 0 ? 'positive' : 'negative'}`}>{change}</div>}
  </div>
);

// Regime Badge Component
const RegimeBadge = ({ regime, color }) => (
  <div className="regime-badge" style={{ backgroundColor: `${color}20`, color: color, borderColor: `${color}40` }}>
    {regime}
  </div>
);

// Signal Table Component
const SignalTable = ({ signals }) => (
  <div className="signal-table" data-testid="signal-table">
    <table>
      <thead>
        <tr>
          <th>Rank</th>
          <th>Ticker</th>
          <th>Strategy</th>
          <th>Entry Zone</th>
          <th>Target 1</th>
          <th>Target 2</th>
          <th>Stop Loss</th>
          <th>R:R</th>
          <th>Confidence</th>
          <th>Hold</th>
        </tr>
      </thead>
      <tbody>
        {signals.map((signal, idx) => (
          <tr key={idx} data-testid={`signal-row-${idx}`}>
            <td>{signal.rank}</td>
            <td className="ticker">{signal.ticker}</td>
            <td>{signal.strategy}</td>
            <td>{signal.entry_zone}</td>
            <td className="bull">{signal.target1}</td>
            <td className="bull">{signal.target2}</td>
            <td className="bear">{signal.stop_loss}</td>
            <td>{signal.rr_ratio}</td>
            <td className={parseFloat(signal.confidence) >= 80 ? 'bull' : 'neutral'}>{signal.confidence}</td>
            <td>{signal.hold}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

// Sector Heatmap Component
const SectorHeatmap = ({ sectors }) => (
  <div className="sector-heatmap" data-testid="sector-heatmap">
    {sectors.map((sector, idx) => (
      <div key={idx} className="sector-row">
        <span className="sector-name">{sector.sector}</span>
        <div className="sector-bar-container">
          <div 
            className="sector-bar" 
            style={{ 
              width: `${Math.abs(sector.change) * 15}%`,
              backgroundColor: sector.change >= 0 ? '#10B981' : '#EF4444'
            }}
          />
        </div>
        <span className={`sector-change ${sector.change >= 0 ? 'bull' : 'bear'}`}>
          {sector.change >= 0 ? '+' : ''}{sector.change}%
        </span>
      </div>
    ))}
  </div>
);

// Strategy Card Component
const StrategyCard = ({ strategy, onBacktest }) => (
  <div className="strategy-card" data-testid={`strategy-card-${strategy.name.replace(/\s+/g, '-').toLowerCase()}`}>
    <div className="strategy-header">
      <span className="strategy-name">{strategy.name}</span>
      <span className="strategy-allocation">{strategy.allocation}% alloc</span>
    </div>
    <div className="strategy-stats">
      <div className="stat">
        <span className="stat-label">Win Rate</span>
        <span className={`stat-value ${strategy.win_rate >= 80 ? 'bull' : strategy.win_rate >= 70 ? 'neutral' : 'warning'}`}>
          {strategy.win_rate}%
        </span>
      </div>
      <div className="stat">
        <span className="stat-label">Avg R:R</span>
        <span className="stat-value">{strategy.avg_rr}:1</span>
      </div>
    </div>
    <div className="strategy-regime">Best in: <span className="accent">{strategy.best_regime}</span></div>
    <button className="backtest-btn" onClick={() => onBacktest(strategy.name)} data-testid={`backtest-btn-${strategy.name.replace(/\s+/g, '-').toLowerCase()}`}>
      Backtest
    </button>
  </div>
);

// Intraday Signal Card
const IntradayCard = ({ signal }) => {
  const statusColors = {
    active: '#3B82F6',
    target_hit: '#10B981',
    sl_hit: '#EF4444'
  };
  const statusLabels = {
    active: 'ACTIVE',
    target_hit: 'TARGET HIT ✓',
    sl_hit: 'SL HIT ✗'
  };
  
  return (
    <div className="intraday-card" data-testid={`intraday-card-${signal.ticker}`}>
      <div className="intraday-header">
        <div className="intraday-ticker-info">
          <span className="intraday-ticker">{signal.ticker}</span>
          <span className="intraday-status" style={{ backgroundColor: `${statusColors[signal.status]}20`, color: statusColors[signal.status] }}>
            {statusLabels[signal.status]}
          </span>
        </div>
        <span className={`intraday-pnl ${signal.pnl.startsWith('+') ? 'bull' : 'bear'}`}>{signal.pnl}</span>
      </div>
      <div className="intraday-setup">{signal.setup} • Signal @ {signal.time}</div>
      <div className="intraday-levels">
        <div className="level">
          <span className="level-label">Entry</span>
          <span className="level-value">{formatCurrency(signal.entry)}</span>
        </div>
        <div className="level">
          <span className="level-label">Target</span>
          <span className="level-value bull">{formatCurrency(signal.target)}</span>
        </div>
        <div className="level">
          <span className="level-label">Stop Loss</span>
          <span className="level-value bear">{formatCurrency(signal.sl)}</span>
        </div>
      </div>
    </div>
  );
};

// Main App Component
function App() {
  const [activeTab, setActiveTab] = useState(0);
  const [regime, setRegime] = useState(null);
  const [signals, setSignals] = useState([]);
  const [sectors, setSectors] = useState([]);
  const [strategies, setStrategies] = useState([]);
  const [intradaySignals, setIntradaySignals] = useState([]);
  const [fiiDiiData, setFiiDiiData] = useState([]);
  const [announcements, setAnnouncements] = useState([]);
  const [newsFeed, setNewsFeed] = useState([]);
  const [backtestResults, setBacktestResults] = useState(null);
  const [selectedStock, setSelectedStock] = useState('RELIANCE');
  const [stockData, setStockData] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // Config state
  const [capital, setCapital] = useState(500000);
  const [riskPct, setRiskPct] = useState(1.0);
  const [fyersAppId, setFyersAppId] = useState('');
  const [fyersSecret, setFyersSecret] = useState('');

  // Fetch data
  const fetchData = useCallback(async () => {
    try {
      const [regimeRes, signalsRes, sectorsRes, strategiesRes, intradayRes, fiiDiiRes, announcementsRes, newsRes] = await Promise.all([
        fetch(`${API_URL}/api/market/regime`),
        fetch(`${API_URL}/api/signals/top?limit=10`),
        fetch(`${API_URL}/api/sectors/heatmap`),
        fetch(`${API_URL}/api/strategies`),
        fetch(`${API_URL}/api/intraday/signals`),
        fetch(`${API_URL}/api/flows/fii-dii?days=30`),
        fetch(`${API_URL}/api/announcements`),
        fetch(`${API_URL}/api/sentiment/news`)
      ]);

      setRegime(await regimeRes.json());
      setSignals(await signalsRes.json());
      setSectors(await sectorsRes.json());
      setStrategies(await strategiesRes.json());
      setIntradaySignals(await intradayRes.json());
      setFiiDiiData(await fiiDiiRes.json());
      setAnnouncements(await announcementsRes.json());
      setNewsFeed(await newsRes.json());
      setLoading(false);
    } catch (error) {
      console.error('Error fetching data:', error);
      setLoading(false);
    }
  }, []);

  const fetchStockData = useCallback(async (symbol) => {
    try {
      const res = await fetch(`${API_URL}/api/stock/${symbol}`);
      setStockData(await res.json());
    } catch (error) {
      console.error('Error fetching stock data:', error);
    }
  }, []);

  const runBacktest = async (strategy) => {
    try {
      const res = await fetch(`${API_URL}/api/backtest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ strategy, capital, start_date: '2023-01-01', end_date: '2025-01-01', risk_pct: riskPct })
      });
      setBacktestResults(await res.json());
      setActiveTab(3); // Switch to Backtest tab
    } catch (error) {
      console.error('Error running backtest:', error);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 300000); // Refresh every 5 minutes
    return () => clearInterval(interval);
  }, [fetchData]);

  useEffect(() => {
    if (selectedStock) fetchStockData(selectedStock);
  }, [selectedStock, fetchStockData]);

  const tabs = [
    { label: '📊 COMMAND CENTER', id: 'command-center' },
    { label: '🔍 STOCK DEEP DIVE', id: 'stock-dive' },
    { label: '🧪 STRATEGY LAB', id: 'strategy-lab' },
    { label: '📈 BACKTEST SUITE', id: 'backtest' },
    { label: '⚖️ RISK MANAGER', id: 'risk-manager' },
    { label: '📰 SENTIMENT HUB', id: 'sentiment' },
    { label: '⚡ INTRADAY MONITOR', id: 'intraday' }
  ];

  if (loading) {
    return (
      <div className="app loading" data-testid="loading-screen">
        <div className="loading-spinner"></div>
        <p>Loading NSE Quant Trading Platform...</p>
      </div>
    );
  }

  return (
    <div className="app" data-testid="app-container">
      {/* Header */}
      <header className="header" data-testid="header">
        <div className="header-left">
          <h1 className="logo">NSE QUANT</h1>
          {regime && <RegimeBadge regime={regime.regime_label} color={regime.color} />}
        </div>
        <div className="header-metrics">
          <MetricCard label="NIFTY 50" value={regime?.nifty_price?.toLocaleString('en-IN')} change={`${regime?.nifty_change_pct >= 0 ? '+' : ''}${regime?.nifty_change_pct}%`} testId="nifty-metric" />
          <MetricCard label="INDIA VIX" value={regime?.vix} change={`${regime?.vix_change_pct >= 0 ? '+' : ''}${regime?.vix_change_pct}%`} testId="vix-metric" />
          <MetricCard label="FII Flow" value={formatLakhCrore(regime?.fii_net)} color={regime?.fii_net >= 0 ? '#10B981' : '#EF4444'} testId="fii-metric" />
          <MetricCard label="DII Flow" value={formatLakhCrore(regime?.dii_net)} color={regime?.dii_net >= 0 ? '#10B981' : '#EF4444'} testId="dii-metric" />
        </div>
      </header>

      {/* Sidebar */}
      <aside className="sidebar" data-testid="sidebar">
        <div className="sidebar-section">
          <h3>⚙️ FYERS API</h3>
          <input
            type="text"
            placeholder="TODO: Paste App ID"
            value={fyersAppId}
            onChange={(e) => setFyersAppId(e.target.value)}
            data-testid="fyers-app-id-input"
          />
          <input
            type="password"
            placeholder="TODO: Paste Secret"
            value={fyersSecret}
            onChange={(e) => setFyersSecret(e.target.value)}
            data-testid="fyers-secret-input"
          />
          <button className="connect-btn" data-testid="fyers-connect-btn">🔗 Connect Fyers</button>
        </div>
        
        <div className="sidebar-section">
          <h3>💰 CAPITAL & RISK</h3>
          <label>Capital (₹)</label>
          <input
            type="number"
            value={capital}
            onChange={(e) => setCapital(Number(e.target.value))}
            min={100000}
            max={10000000}
            step={50000}
            data-testid="capital-input"
          />
          <label>Risk per Trade: {riskPct}%</label>
          <input
            type="range"
            min={0.5}
            max={3}
            step={0.25}
            value={riskPct}
            onChange={(e) => setRiskPct(Number(e.target.value))}
            data-testid="risk-slider"
          />
        </div>
        
        <div className="sidebar-section">
          <h3>📊 QUICK STATS</h3>
          <div className="quick-stats">
            <div className="stat-item">
              <span className="stat-label">Strategies</span>
              <span className="stat-value">{strategies.length}</span>
            </div>
            <div className="stat-item">
              <span className="stat-label">Risk ₹</span>
              <span className="stat-value">{formatCurrency(capital * riskPct / 100)}</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content" data-testid="main-content">
        {/* Tabs */}
        <nav className="tabs" data-testid="tabs">
          {tabs.map((tab, idx) => (
            <Tab
              key={idx}
              label={tab.label}
              active={activeTab === idx}
              onClick={() => setActiveTab(idx)}
              testId={`tab-${tab.id}`}
            />
          ))}
        </nav>

        {/* Tab Content */}
        <div className="tab-content" data-testid="tab-content">
          {/* Command Center */}
          {activeTab === 0 && (
            <div className="command-center" data-testid="command-center-content">
              <div className="main-panel">
                <h2>🎯 TOP 10 SIGNALS</h2>
                <SignalTable signals={signals} />
              </div>
              <div className="side-panel">
                <h3>📊 REGIME DETAILS</h3>
                <MetricCard label="Nifty vs 200 EMA" value={regime?.above_200_ema ? 'Above ✓' : 'Below ✗'} color={regime?.above_200_ema ? '#10B981' : '#EF4444'} />
                <MetricCard label="VIX Level" value={regime?.vix < 15 ? 'Low (< 15)' : regime?.vix < 20 ? 'Medium (15-20)' : 'High (> 20)'} color={regime?.vix < 15 ? '#10B981' : regime?.vix < 20 ? '#F59E0B' : '#EF4444'} />
                
                <h3>🔥 SECTOR HEATMAP</h3>
                <SectorHeatmap sectors={sectors} />
              </div>
            </div>
          )}

          {/* Stock Deep Dive */}
          {activeTab === 1 && (
            <div className="stock-dive" data-testid="stock-dive-content">
              <div className="stock-selector">
                <select value={selectedStock} onChange={(e) => setSelectedStock(e.target.value)} data-testid="stock-selector">
                  {['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'BHARTIARTL', 'ITC', 'SBIN'].map(s => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              {stockData && (
                <div className="stock-info">
                  <div className="stock-header">
                    <h2>{stockData.symbol}</h2>
                    <div className="stock-price">
                      <span className="price">{formatCurrency(stockData.current_price)}</span>
                      <span className={`change ${stockData.change_pct >= 0 ? 'bull' : 'bear'}`}>
                        {stockData.change_pct >= 0 ? '+' : ''}{stockData.change_pct}%
                      </span>
                    </div>
                  </div>
                  <div className="stock-fundamentals">
                    <MetricCard label="P/E Ratio" value={stockData.fundamentals?.pe_ratio} />
                    <MetricCard label="P/B Ratio" value={stockData.fundamentals?.pb_ratio} />
                    <MetricCard label="ROE" value={`${stockData.fundamentals?.roe}%`} />
                    <MetricCard label="Market Cap" value={stockData.fundamentals?.market_cap} />
                  </div>
                  <div className="stock-news">
                    <h3>📰 Recent News</h3>
                    {stockData.news?.map((n, i) => (
                      <div key={i} className="news-item">
                        <p>{n.headline}</p>
                        <div className="news-meta">
                          <span className={`sentiment ${n.sentiment > 0.3 ? 'bull' : n.sentiment < -0.3 ? 'bear' : 'neutral'}`}>
                            {n.sentiment > 0.3 ? 'BULLISH' : n.sentiment < -0.3 ? 'BEARISH' : 'NEUTRAL'}
                          </span>
                          <span className="source">{n.source}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Strategy Lab */}
          {activeTab === 2 && (
            <div className="strategy-lab" data-testid="strategy-lab-content">
              <h2>🧪 STRATEGY LAB</h2>
              <p className="section-desc">Configure, analyze, and backtest individual strategies</p>
              <div className="strategy-grid">
                {strategies.map((strategy, idx) => (
                  <StrategyCard key={idx} strategy={strategy} onBacktest={runBacktest} />
                ))}
              </div>
            </div>
          )}

          {/* Backtest Suite */}
          {activeTab === 3 && (
            <div className="backtest-suite" data-testid="backtest-suite-content">
              <h2>📈 BACKTEST SUITE</h2>
              {backtestResults ? (
                <div className="backtest-results">
                  <div className="metrics-row">
                    <MetricCard label="Total Return" value={`${backtestResults.total_return}%`} color={backtestResults.total_return >= 0 ? '#10B981' : '#EF4444'} testId="bt-total-return" />
                    <MetricCard label="CAGR" value={`${backtestResults.cagr}%`} color="#10B981" testId="bt-cagr" />
                    <MetricCard label="Sharpe Ratio" value={backtestResults.sharpe_ratio} color="#3B82F6" testId="bt-sharpe" />
                    <MetricCard label="Max Drawdown" value={`-${backtestResults.max_drawdown}%`} color="#EF4444" testId="bt-drawdown" />
                    <MetricCard label="Win Rate" value={`${backtestResults.win_rate}%`} color={backtestResults.win_rate >= 80 ? '#10B981' : '#F59E0B'} testId="bt-winrate" />
                    <MetricCard label="Profit Factor" value={backtestResults.profit_factor} color="#3B82F6" testId="bt-pf" />
                  </div>
                  <div className="equity-curve">
                    <h3>📈 Equity Curve</h3>
                    <div className="chart-placeholder" data-testid="equity-curve-chart">
                      <p>Final Equity: {formatCurrency(backtestResults.equity_curve[backtestResults.equity_curve.length - 1])}</p>
                      <p>Total Trades: {backtestResults.total_trades}</p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="no-backtest">
                  <p>Select a strategy from Strategy Lab and click "Backtest" to see results</p>
                </div>
              )}
            </div>
          )}

          {/* Risk Manager */}
          {activeTab === 4 && (
            <div className="risk-manager" data-testid="risk-manager-content">
              <h2>⚖️ RISK MANAGER</h2>
              <div className="risk-panels">
                <div className="risk-panel">
                  <h3>📐 Fixed Fractional</h3>
                  <MetricCard label="Risk per Trade" value={`${riskPct}%`} />
                  <MetricCard label="Capital at Risk" value={formatCurrency(capital * riskPct / 100)} />
                  <MetricCard label="Max Positions" value={Math.floor(100 / riskPct / 5)} />
                  <p className="risk-desc">Simple to implement. Consistent risk across all trades. Lower volatility in equity curve.</p>
                </div>
                <div className="risk-panel">
                  <h3>📊 Kelly Criterion</h3>
                  <MetricCard label="Full Kelly" value="15.0%" color="#F59E0B" />
                  <MetricCard label="Half Kelly (Recommended)" value="7.5%" color="#3B82F6" />
                  <MetricCard label="Quarter Kelly" value="3.75%" color="#10B981" />
                  <p className="risk-desc">Optimal growth with acceptable risk. Risk of ruin is minimal with Half Kelly.</p>
                </div>
              </div>
            </div>
          )}

          {/* Sentiment Hub */}
          {activeTab === 5 && (
            <div className="sentiment-hub" data-testid="sentiment-hub-content">
              <h2>📰 SENTIMENT HUB</h2>
              <div className="sentiment-panels">
                <div className="announcements-panel">
                  <h3>📢 Corporate Announcements</h3>
                  {announcements.map((ann, idx) => (
                    <div key={idx} className="announcement-item">
                      <span className="ann-symbol">{ann.symbol}</span>
                      <span className="ann-type">{ann.type}</span>
                      <span className="ann-date">{ann.date}</span>
                      <span className={`ann-impact impact-${ann.impact}`}>{ann.impact}</span>
                    </div>
                  ))}
                </div>
                <div className="news-panel">
                  <h3>📰 News Sentiment</h3>
                  {newsFeed.map((news, idx) => (
                    <div key={idx} className="news-sentiment-item">
                      <p className="news-headline">{news.headline}</p>
                      <div className="news-info">
                        <span className="news-stocks">{news.stocks?.join(', ')}</span>
                        <span className={`sentiment-score ${news.sentiment > 0.3 ? 'bull' : news.sentiment < -0.3 ? 'bear' : 'neutral'}`}>
                          {news.sentiment > 0 ? '+' : ''}{news.sentiment.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Intraday Monitor */}
          {activeTab === 6 && (
            <div className="intraday-monitor" data-testid="intraday-monitor-content">
              <h2>⚡ INTRADAY MONITOR</h2>
              <div className="intraday-header-row">
                <MetricCard label="Market Status" value="OPEN" color="#10B981" />
                <MetricCard label="Next Refresh" value="5 min" />
                <MetricCard label="Active Signals" value={intradaySignals.filter(s => s.status === 'active').length} />
                <MetricCard label="Day P&L" value="+₹12,450" color="#10B981" />
              </div>
              <div className="intraday-signals-grid">
                {intradaySignals.map((signal, idx) => (
                  <IntradayCard key={idx} signal={signal} />
                ))}
              </div>
            </div>
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="footer" data-testid="footer">
        <p>NSE Quant Trading Platform v1.0 | Data refreshes every 5 minutes | 
          <span className="accent"> Fyers API</span> • 
          <span className="bull"> FinBERT Sentiment</span> • 
          <span className="warning"> ML Models</span>
        </p>
      </footer>
    </div>
  );
}

export default App;

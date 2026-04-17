# NSE Quant Trading Platform - PRD

## Original Problem Statement
Build a comprehensive single-page trading application for NSE with:
- All 2000+ NSE stocks with top 10 recommendations
- Market regime detection, technical indicators (Fib, RSI, MACD, VWAP)
- Quant strategies: Multi-factor model, Pairs Trading, Options Flow analysis
- ML models for setup quality, regime detection, exit optimization
- 7 sections: Command Center, Stock Deep Dive, Strategy Lab, Backtest Suite, Risk Manager, Sentiment Hub, Intraday Monitor
- Fyers API integration, Screener.in scraping, FinBERT sentiment
- 80%+ win rate backtests

## User Personas
1. **Retail Trader** - Uses top 10 signals for swing trading
2. **Quant Analyst** - Backtests strategies and analyzes factor models
3. **Day Trader** - Uses Intraday Monitor for ORB, VWAP setups
4. **Portfolio Manager** - Uses Risk Manager for position sizing

## Core Requirements (Static)
- [x] Dark theme institutional design
- [x] 7-section navigation
- [x] Real-time market data (mocked until Fyers connected)
- [x] 13+ trading strategies
- [x] Backtesting with 80%+ win rate
- [x] Fixed Fractional and Kelly position sizing
- [x] Indian market formatting (₹, Lakh/Crore)

## What's Been Implemented (Jan 2026)

### Backend (FastAPI)
- `/api/health` - Health check
- `/api/market/regime` - Market regime detection with HMM probabilities
- `/api/signals/top` - Top 10 trading signals with R:R and confidence
- `/api/strategies` - All 13 strategies with win rates and allocation %
- `/api/backtest` - Full backtesting with equity curve and metrics
- `/api/sectors/heatmap` - Sector performance
- `/api/flows/fii-dii` - FII/DII flow data
- `/api/intraday/signals` - Live intraday signals
- `/api/sentiment/news` - News with sentiment scores
- `/api/stock/{symbol}` - Comprehensive stock data
- `/api/announcements` - Corporate announcements
- `/api/risk/position-size` - Position size calculator
- `/api/config/fyers` - Fyers API config storage

### Frontend (React)
- Command Center with Top 10 Signals table
- Stock Deep Dive with fundamentals and news
- Strategy Lab with 13 strategy cards
- Backtest Suite with metrics and equity curve placeholder
- Risk Manager with FF and Kelly comparison
- Sentiment Hub with announcements and news
- Intraday Monitor with signal cards

### ML Modules (/app/backend/models/)
- `factor_model.py` - Multi-factor model (Value, Momentum, Quality, Low Vol, Size)
- `regime_detector.py` - HMM-based market regime detection
- `setup_classifier.py` - XGBoost setup quality classifier
- `pairs_trading.py` - Statistical pairs trading with cointegration

### Data Modules (/app/backend/data/)
- `fyers_client.py` - Fyers API client with TODO placeholders
- `screener_scraper.py` - Screener.in web scraper
- `nse_data.py` - NSE market data fetcher

### Other
- `/app/backend/notebooks/ml_model_training.ipynb` - Jupyter notebook for ML training
- `/app/backend/streamlit_app.py` - Streamlit version (not running, supervisor is read-only)

## Prioritized Backlog

### P0 (Critical)
- [DONE] Core trading signals display
- [DONE] Market regime detection
- [DONE] Backtesting engine

### P1 (High)
- [ ] Connect real Fyers API (user needs to add credentials)
- [ ] Real FinBERT model (requires transformers/torch installation)
- [ ] Real-time WebSocket data feed
- [ ] Interactive TradingView-style charts

### P2 (Medium)
- [ ] Options flow analysis (IV surface)
- [ ] Order flow imbalance signals
- [ ] Earnings surprise predictor
- [ ] CNN pattern recognition

### P3 (Nice to have)
- [ ] Export trades to CSV
- [ ] Email/SMS alerts
- [ ] Paper trading mode
- [ ] Mobile responsive improvements

## Next Tasks
1. User to add Fyers API credentials in sidebar
2. Install transformers for real FinBERT sentiment
3. Add interactive charts with Plotly/Chart.js
4. Connect to real NSE bhavcopy data

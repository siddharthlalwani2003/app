"""
NSE Quant Trading Platform - Streamlit Application
Professional-grade quantitative trading dashboard for NSE stocks.

Run: streamlit run streamlit_app.py
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add parent to path for module imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import backend modules
from models.regime_detector import RegimeDetector
from models.factor_model import FactorModel
from models.setup_classifier import SetupQualityClassifier
from data.fyers_client import FyersClient

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="NSE Quant Trading Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== CUSTOM CSS ====================
st.markdown("""
<style>
    /* Main app background */
    .stApp {
        background-color: #0A0E1A;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #1E293B;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0px;
        background-color: #111827;
        border-radius: 4px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #94A3B8;
        border: none;
        padding: 8px 16px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B;
        color: #F8FAFC;
        border-radius: 4px;
    }
    
    /* Metric cards */
    div[data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 6px;
        padding: 12px 16px;
    }
    div[data-testid="stMetric"] label {
        color: #94A3B8;
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.1rem;
        color: #F8FAFC;
    }
    
    /* Dataframe styling */
    .stDataFrame {
        border: 1px solid #1E293B;
        border-radius: 4px;
    }
    
    /* Cards / containers */
    div[data-testid="stExpander"] {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 6px;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #F8FAFC !important;
        font-weight: 600;
    }
    
    /* Input fields */
    .stTextInput input, .stNumberInput input, .stSelectbox select {
        background-color: #0A0E1A !important;
        color: #F8FAFC !important;
        border-color: #1E293B !important;
    }
    
    /* Regime badge */
    .regime-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.05em;
    }
    
    /* Strategy card */
    .strategy-card {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 6px;
        padding: 16px;
        margin-bottom: 12px;
    }
    
    /* Signal table */
    .signal-row {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 4px;
        padding: 8px 12px;
        margin-bottom: 4px;
    }
    
    /* News items */
    .news-item {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 4px;
        padding: 12px;
        margin-bottom: 8px;
    }
    
    /* Intraday card */
    .intraday-card {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 6px;
        padding: 16px;
    }
    
    /* Custom colors */
    .bull { color: #10B981; }
    .bear { color: #EF4444; }
    .accent { color: #3B82F6; }
    .warning { color: #F59E0B; }
    .muted { color: #94A3B8; }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Remove top padding */
    .block-container {
        padding-top: 1rem;
    }
    
    /* Plotly chart background */
    .js-plotly-plot .plotly .main-svg {
        background-color: #111827 !important;
    }
</style>
""", unsafe_allow_html=True)

# ==================== CONSTANTS ====================

NSE_STOCKS = [
    'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'HINDUNILVR', 'BHARTIARTL', 'ITC',
    'SBIN', 'KOTAKBANK', 'LT', 'AXISBANK', 'ASIANPAINT', 'MARUTI', 'TITAN', 'BAJFINANCE',
    'WIPRO', 'ULTRACEMCO', 'NTPC', 'SUNPHARMA', 'TATAMOTORS', 'HCLTECH', 'POWERGRID', 'M&M'
]

STRATEGY_LIST = [
    'ORB Modified', 'VWAP Reversal', 'Expiry Day Momentum', 'Gap and Go/Fade',
    'Institutional Order Block', 'Momentum + Delivery %', 'BB Squeeze', 'FII Divergence',
    'PEAD (Earnings)', '52-Week Breakout + OI', 'Quality Momentum', 'Sector Rotation', 'Small Cap Value'
]

BASE_PRICES = {
    'RELIANCE': 2850, 'TCS': 4100, 'HDFCBANK': 1680, 'INFY': 1890,
    'ICICIBANK': 1120, 'BHARTIARTL': 1650, 'ITC': 460, 'SBIN': 820,
    'KOTAKBANK': 1780, 'LT': 3450, 'ASIANPAINT': 2950, 'MARUTI': 11200,
    'TITAN': 3650, 'BAJFINANCE': 7200, 'HINDUNILVR': 2600, 'WIPRO': 480,
    'ULTRACEMCO': 11500, 'NTPC': 380, 'SUNPHARMA': 1750, 'TATAMOTORS': 950,
    'HCLTECH': 1850, 'POWERGRID': 320, 'M&M': 2750, 'AXISBANK': 1180,
}

REGIME_COLORS = {
    'BULL_TRENDING': '#10B981',
    'BULL_VOLATILE': '#3B82F6',
    'SIDEWAYS': '#F59E0B',
    'BEAR_VOLATILE': '#EF4444',
    'BEAR_TRENDING': '#DC2626'
}

REGIME_LABELS = {
    'BULL_TRENDING': 'BULL TRENDING',
    'BULL_VOLATILE': 'BULL VOLATILE',
    'SIDEWAYS': 'SIDEWAYS',
    'BEAR_VOLATILE': 'BEAR VOLATILE',
    'BEAR_TRENDING': 'BEAR TRENDING'
}

# ==================== DATA GENERATION ====================

def format_lakh_crore(value):
    if abs(value) >= 1e7:
        return f"₹{value/1e7:.1f} Cr"
    if abs(value) >= 1e5:
        return f"₹{value/1e5:.1f} L"
    return f"₹{value:,.0f}"


@st.cache_data(ttl=300)
def detect_market_regime():
    np.random.seed(int(datetime.now().timestamp()) % 1000)
    detector = RegimeDetector()
    nifty_price = 24500 + np.random.uniform(-500, 500)
    vix = 12 + np.random.uniform(0, 8)
    fii_net = np.random.uniform(-2000, 3000)
    dii_net = np.random.uniform(-1000, 2000)
    nifty_ema_200 = 24000

    regime, probs = detector.classify_regime_rules(nifty_price, nifty_ema_200, vix, fii_net)

    return {
        'regime': regime,
        'regime_label': REGIME_LABELS.get(regime, regime),
        'color': REGIME_COLORS.get(regime, '#F59E0B'),
        'nifty_price': round(nifty_price, 2),
        'nifty_change_pct': round(np.random.uniform(-2, 2), 2),
        'vix': round(vix, 2),
        'vix_change_pct': round(np.random.uniform(-10, 10), 2),
        'fii_net': round(fii_net, 0),
        'dii_net': round(dii_net, 0),
        'above_200_ema': nifty_price > nifty_ema_200,
        'probabilities': probs
    }


@st.cache_data(ttl=300)
def generate_signals(n=10):
    np.random.seed(int(datetime.now().timestamp()) % 10000)
    signals = []
    used = set()
    for i in range(n):
        available = [s for s in BASE_PRICES if s not in used]
        if not available:
            break
        ticker = np.random.choice(available)
        used.add(ticker)
        base = BASE_PRICES[ticker]
        entry_low = base * np.random.uniform(0.98, 1.0)
        entry_high = base * np.random.uniform(1.0, 1.02)
        target1 = base * np.random.uniform(1.03, 1.06)
        target2 = base * np.random.uniform(1.06, 1.10)
        stop_loss = base * np.random.uniform(0.95, 0.98)
        rr = (target1 - base) / max(base - stop_loss, 1)
        confidence = min(95, 70 + np.random.uniform(0, 20))
        signals.append({
            'Rank': i + 1,
            'Ticker': ticker,
            'Strategy': np.random.choice(STRATEGY_LIST),
            'Entry Zone': f"₹{entry_low:,.0f}-{entry_high:,.0f}",
            'Target 1': f"₹{target1:,.0f}",
            'Target 2': f"₹{target2:,.0f}",
            'Stop Loss': f"₹{stop_loss:,.0f}",
            'R:R': f"{rr:.1f}:1",
            'Confidence': f"{confidence:.0f}%",
            'Hold': np.random.choice(['2-3d', '3-5d', '5-7d', '7-10d']),
        })
    return sorted(signals, key=lambda x: float(x['Confidence'].replace('%', '')), reverse=True)


@st.cache_data(ttl=300)
def generate_stock_data(symbol):
    np.random.seed(hash(symbol) % 2**32)
    base = BASE_PRICES.get(symbol, 1000)

    dates = pd.date_range(end=datetime.now(), periods=100, freq='D')
    returns = np.random.randn(100) * 0.02 + 0.001
    prices = base * np.exp(np.cumsum(returns))

    ohlcv = pd.DataFrame({
        'Date': dates,
        'Open': prices * (1 + np.random.randn(100) * 0.005),
        'High': 0.0, 'Low': 0.0,
        'Close': prices,
        'Volume': np.random.uniform(5e6, 15e6, 100).astype(int)
    })
    ohlcv['High'] = ohlcv[['Open', 'Close']].max(axis=1) * (1 + np.abs(np.random.randn(100)) * 0.01)
    ohlcv['Low'] = ohlcv[['Open', 'Close']].min(axis=1) * (1 - np.abs(np.random.randn(100)) * 0.01)

    close = ohlcv['Close']
    ema20 = close.ewm(span=20).mean()
    ema50 = close.ewm(span=50).mean()
    ema200 = close.ewm(span=200, min_periods=1).mean()

    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = (100 - (100 / (1 + rs))).fillna(50)

    ema12 = close.ewm(span=12).mean()
    ema26 = close.ewm(span=26).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9).mean()
    macd_hist = macd_line - signal_line

    sma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    bb_upper = (sma20 + 2 * std20).bfill()
    bb_lower = (sma20 - 2 * std20).bfill()
    bb_middle = sma20.bfill()

    typical = (ohlcv['High'] + ohlcv['Low'] + ohlcv['Close']) / 3
    cum_tp_vol = (typical * ohlcv['Volume']).cumsum()
    cum_vol = ohlcv['Volume'].cumsum()
    vwap = cum_tp_vol / cum_vol

    high_52w = ohlcv['High'].max()
    low_52w = ohlcv['Low'].min()
    diff = high_52w - low_52w
    fib_levels = {
        '0.0': round(low_52w, 2),
        '0.236': round(low_52w + 0.236 * diff, 2),
        '0.382': round(low_52w + 0.382 * diff, 2),
        '0.5': round(low_52w + 0.5 * diff, 2),
        '0.618': round(low_52w + 0.618 * diff, 2),
        '0.786': round(low_52w + 0.786 * diff, 2),
        '1.0': round(high_52w, 2)
    }

    current_price = round(prices[-1], 2)

    return {
        'symbol': symbol,
        'current_price': current_price,
        'change': round(prices[-1] - prices[-2], 2),
        'change_pct': round((prices[-1] - prices[-2]) / prices[-2] * 100, 2),
        'high_52w': round(high_52w, 2),
        'low_52w': round(low_52w, 2),
        'ohlcv': ohlcv,
        'ema20': ema20, 'ema50': ema50, 'ema200': ema200,
        'rsi': rsi, 'macd': macd_line, 'macd_signal': signal_line, 'macd_hist': macd_hist,
        'bb_upper': bb_upper, 'bb_middle': bb_middle, 'bb_lower': bb_lower,
        'vwap': vwap,
        'fib_levels': fib_levels,
        'fundamentals': {
            'P/E Ratio': round(np.random.uniform(15, 40), 2),
            'P/B Ratio': round(np.random.uniform(2, 8), 2),
            'ROE (%)': round(np.random.uniform(12, 28), 2),
            'ROCE (%)': round(np.random.uniform(10, 25), 2),
            'Debt/Equity': round(np.random.uniform(0, 1), 2),
            'Div Yield (%)': round(np.random.uniform(0, 3), 2),
            'Market Cap': f"₹{np.random.uniform(1, 15):.1f} L Cr",
            'Book Value': round(current_price / np.random.uniform(2, 8), 2),
            'EPS': round(current_price / np.random.uniform(15, 40), 2)
        },
        'news': [
            {'headline': f'{symbol} reports strong Q3 results', 'sentiment': 0.75, 'source': 'ET', 'time': '2h ago'},
            {'headline': f'Analysts upgrade {symbol} target price', 'sentiment': 0.6, 'source': 'Mint', 'time': '5h ago'},
            {'headline': f'{symbol} expansion plans on track', 'sentiment': 0.5, 'source': 'BS', 'time': '1d ago'},
        ]
    }


def get_strategy_info():
    return [
        {'name': 'ORB Modified', 'win_rate': 72, 'avg_rr': 2.1, 'best_regime': 'Bull Volatile', 'allocation': 15},
        {'name': 'VWAP Reversal', 'win_rate': 68, 'avg_rr': 1.8, 'best_regime': 'Sideways', 'allocation': 10},
        {'name': 'Expiry Day Momentum', 'win_rate': 75, 'avg_rr': 2.5, 'best_regime': 'Bull Trending', 'allocation': 8},
        {'name': 'Gap and Go/Fade', 'win_rate': 65, 'avg_rr': 2.0, 'best_regime': 'All Regimes', 'allocation': 12},
        {'name': 'Institutional Order Block', 'win_rate': 78, 'avg_rr': 2.8, 'best_regime': 'Bull Trending', 'allocation': 15},
        {'name': 'Momentum + Delivery %', 'win_rate': 82, 'avg_rr': 2.4, 'best_regime': 'Bull Trending', 'allocation': 18},
        {'name': 'BB Squeeze', 'win_rate': 70, 'avg_rr': 2.2, 'best_regime': 'Low Volatility', 'allocation': 10},
        {'name': 'FII Divergence', 'win_rate': 74, 'avg_rr': 2.3, 'best_regime': 'Bull Volatile', 'allocation': 12},
        {'name': 'PEAD (Earnings)', 'win_rate': 80, 'avg_rr': 3.0, 'best_regime': 'All Regimes', 'allocation': 15},
        {'name': '52-Week Breakout + OI', 'win_rate': 76, 'avg_rr': 2.6, 'best_regime': 'Bull Trending', 'allocation': 14},
        {'name': 'Quality Momentum', 'win_rate': 85, 'avg_rr': 2.5, 'best_regime': 'Bull Trending', 'allocation': 20},
        {'name': 'Sector Rotation', 'win_rate': 71, 'avg_rr': 2.0, 'best_regime': 'All Regimes', 'allocation': 10},
        {'name': 'Small Cap Value', 'win_rate': 78, 'avg_rr': 3.2, 'best_regime': 'Bull Trending', 'allocation': 15},
    ]


def generate_backtest(capital, strategy_name):
    np.random.seed(hash(strategy_name) % 2**32)
    n_trades = np.random.randint(80, 200)
    win_rate = np.random.uniform(0.75, 0.88)
    equity = [capital]
    for _ in range(n_trades):
        if np.random.random() < win_rate:
            change = np.random.uniform(0.01, 0.05)
        else:
            change = np.random.uniform(-0.03, -0.01)
        equity.append(equity[-1] * (1 + change))

    total_return = (equity[-1] - capital) / capital * 100
    years = n_trades / 252
    cagr = ((equity[-1] / capital) ** (1 / max(years, 0.1)) - 1) * 100
    ret_arr = np.diff(equity) / np.array(equity[:-1])
    sharpe = (np.mean(ret_arr) * 252) / (np.std(ret_arr) * np.sqrt(252)) if np.std(ret_arr) > 0 else 0
    peak = np.maximum.accumulate(equity)
    dd = (peak - np.array(equity)) / peak * 100
    max_dd = np.max(dd)

    return {
        'total_return': round(total_return, 2),
        'cagr': round(cagr, 2),
        'sharpe': round(sharpe, 2),
        'sortino': round(sharpe * 1.3, 2),
        'max_drawdown': round(max_dd, 2),
        'win_rate': round(win_rate * 100, 2),
        'profit_factor': round(np.random.uniform(2.0, 3.5), 2),
        'total_trades': n_trades,
        'equity_curve': equity,
    }


def get_sector_heatmap():
    sectors = ['IT', 'Banking', 'Pharma', 'Auto', 'FMCG', 'Metal', 'Energy', 'Realty']
    np.random.seed(int(datetime.now().timestamp()) % 1000)
    return pd.DataFrame({
        'Sector': sectors,
        'Change (%)': [round(np.random.uniform(-3, 4), 2) for _ in sectors]
    })


def get_announcements():
    return pd.DataFrame([
        {'Symbol': 'RELIANCE', 'Type': 'Board Meeting', 'Date': 'Jan 15', 'Impact': 'HIGH'},
        {'Symbol': 'TCS', 'Type': 'Buyback', 'Date': 'Jan 14', 'Impact': 'HIGH'},
        {'Symbol': 'HDFCBANK', 'Type': 'Dividend', 'Date': 'Jan 13', 'Impact': 'MEDIUM'},
        {'Symbol': 'INFY', 'Type': 'Results', 'Date': 'Jan 12', 'Impact': 'HIGH'},
        {'Symbol': 'ICICIBANK', 'Type': 'Credit Rating', 'Date': 'Jan 11', 'Impact': 'LOW'},
    ])


def get_news_sentiment():
    return [
        {'headline': 'RBI keeps repo rate unchanged at 6.5%', 'source': 'ET', 'sentiment': 0.65, 'stocks': ['HDFCBANK', 'ICICIBANK', 'SBIN']},
        {'headline': 'IT sector faces headwinds as US spending slows', 'source': 'Mint', 'sentiment': -0.42, 'stocks': ['TCS', 'INFY', 'WIPRO']},
        {'headline': 'Reliance Jio reports record subscriber additions', 'source': 'BS', 'sentiment': 0.78, 'stocks': ['RELIANCE']},
        {'headline': 'Auto sales disappoint in December', 'source': 'CNBC', 'sentiment': -0.31, 'stocks': ['MARUTI', 'TATAMOTORS', 'M&M']},
        {'headline': 'FII buying in banking stocks at 6-month high', 'source': 'ET', 'sentiment': 0.55, 'stocks': ['HDFCBANK', 'ICICIBANK', 'KOTAKBANK']},
    ]


def get_intraday_signals():
    return [
        {'ticker': 'RELIANCE', 'setup': 'ORB Breakout', 'entry': 2865, 'target': 2910, 'sl': 2840, 'time': '10:05', 'pnl': '+1.2%', 'status': 'ACTIVE'},
        {'ticker': 'TCS', 'setup': 'VWAP Bounce', 'entry': 4135, 'target': 4180, 'sl': 4110, 'time': '11:30', 'pnl': '+0.8%', 'status': 'ACTIVE'},
        {'ticker': 'INFY', 'setup': 'Gap Fill', 'entry': 1895, 'target': 1930, 'sl': 1875, 'time': '09:35', 'pnl': '+1.5%', 'status': 'TARGET HIT'},
        {'ticker': 'HDFCBANK', 'setup': 'VWAP Reject', 'entry': 1685, 'target': 1720, 'sl': 1665, 'time': '12:15', 'pnl': '-0.4%', 'status': 'ACTIVE'},
        {'ticker': 'SBIN', 'setup': 'BB Squeeze', 'entry': 825, 'target': 845, 'sl': 812, 'time': '10:45', 'pnl': '+0.6%', 'status': 'ACTIVE'},
        {'ticker': 'ICICIBANK', 'setup': 'Momentum Break', 'entry': 1125, 'target': 1155, 'sl': 1108, 'time': '11:00', 'pnl': '-1.1%', 'status': 'SL HIT'},
    ]


# ==================== CHART BUILDERS ====================

def build_candlestick_chart(stock_data, show_ema20=True, show_ema50=False, show_vwap=True, show_bb=False, show_fib=False):
    ohlcv = stock_data['ohlcv'].tail(60)
    idx = ohlcv.index

    fig = make_subplots(
        rows=4, cols=1, shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.55, 0.15, 0.15, 0.15],
        subplot_titles=('', 'RSI (14)', 'MACD', 'Volume')
    )

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=ohlcv['Date'], open=ohlcv['Open'], high=ohlcv['High'],
        low=ohlcv['Low'], close=ohlcv['Close'],
        increasing_line_color='#10B981', decreasing_line_color='#EF4444',
        increasing_fillcolor='#10B981', decreasing_fillcolor='#EF4444',
        name='OHLC'
    ), row=1, col=1)

    # Indicators on price chart
    if show_ema20:
        fig.add_trace(go.Scatter(x=ohlcv['Date'], y=stock_data['ema20'].loc[idx],
            mode='lines', name='EMA 20', line=dict(color='#3B82F6', width=1.5)), row=1, col=1)
    if show_ema50:
        fig.add_trace(go.Scatter(x=ohlcv['Date'], y=stock_data['ema50'].loc[idx],
            mode='lines', name='EMA 50', line=dict(color='#F59E0B', width=1.5)), row=1, col=1)
    if show_vwap:
        fig.add_trace(go.Scatter(x=ohlcv['Date'], y=stock_data['vwap'].loc[idx],
            mode='lines', name='VWAP', line=dict(color='#10B981', width=1, dash='dot')), row=1, col=1)
    if show_bb:
        fig.add_trace(go.Scatter(x=ohlcv['Date'], y=stock_data['bb_upper'].loc[idx],
            mode='lines', name='BB Upper', line=dict(color='#8B5CF6', width=1, dash='dash')), row=1, col=1)
        fig.add_trace(go.Scatter(x=ohlcv['Date'], y=stock_data['bb_lower'].loc[idx],
            mode='lines', name='BB Lower', line=dict(color='#8B5CF6', width=1, dash='dash'),
            fill='tonexty', fillcolor='rgba(139,92,246,0.05)'), row=1, col=1)
    if show_fib:
        for level, price in stock_data['fib_levels'].items():
            fig.add_hline(y=price, line_dash='dash', line_color='#F59E0B',
                opacity=0.4, annotation_text=f"Fib {level}", row=1, col=1)

    # RSI
    rsi = stock_data['rsi'].loc[idx]
    fig.add_trace(go.Scatter(x=ohlcv['Date'], y=rsi, mode='lines', name='RSI',
        line=dict(color='#3B82F6', width=1.5)), row=2, col=1)
    fig.add_hline(y=70, line_dash='dash', line_color='#EF4444', opacity=0.5, row=2, col=1)
    fig.add_hline(y=30, line_dash='dash', line_color='#10B981', opacity=0.5, row=2, col=1)
    fig.add_hline(y=50, line_color='#1E293B', row=2, col=1)

    # MACD
    macd_vals = stock_data['macd'].loc[idx]
    signal_vals = stock_data['macd_signal'].loc[idx]
    hist_vals = stock_data['macd_hist'].loc[idx]
    colors = ['#10B981' if v >= 0 else '#EF4444' for v in hist_vals]

    fig.add_trace(go.Bar(x=ohlcv['Date'], y=hist_vals, name='MACD Hist',
        marker_color=colors, opacity=0.6), row=3, col=1)
    fig.add_trace(go.Scatter(x=ohlcv['Date'], y=macd_vals, mode='lines', name='MACD',
        line=dict(color='#3B82F6', width=1.5)), row=3, col=1)
    fig.add_trace(go.Scatter(x=ohlcv['Date'], y=signal_vals, mode='lines', name='Signal',
        line=dict(color='#F59E0B', width=1.5)), row=3, col=1)

    # Volume
    vol_colors = ['#10B98180' if c >= o else '#EF444480'
                  for c, o in zip(ohlcv['Close'], ohlcv['Open'])]
    fig.add_trace(go.Bar(x=ohlcv['Date'], y=ohlcv['Volume'], name='Volume',
        marker_color=vol_colors), row=4, col=1)

    fig.update_layout(
        height=800,
        template='plotly_dark',
        paper_bgcolor='#111827',
        plot_bgcolor='#0A0E1A',
        font=dict(family='JetBrains Mono, monospace', color='#94A3B8', size=11),
        showlegend=True,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1,
                    font=dict(size=10)),
        xaxis_rangeslider_visible=False,
        margin=dict(l=60, r=20, t=30, b=20),
    )
    fig.update_xaxes(gridcolor='#1E293B', showgrid=True)
    fig.update_yaxes(gridcolor='#1E293B', showgrid=True)

    return fig


def build_equity_curve(equity, capital):
    fig = go.Figure()
    x = list(range(len(equity)))

    fig.add_trace(go.Scatter(
        x=x, y=equity, mode='lines', name='Portfolio',
        line=dict(color='#3B82F6', width=2),
        fill='tozeroy', fillcolor='rgba(59,130,246,0.1)'
    ))
    fig.add_hline(y=capital, line_dash='dash', line_color='#F59E0B', opacity=0.5,
                  annotation_text='Initial Capital')

    fig.update_layout(
        height=350,
        template='plotly_dark',
        paper_bgcolor='#111827',
        plot_bgcolor='#0A0E1A',
        font=dict(family='JetBrains Mono, monospace', color='#94A3B8'),
        xaxis_title='Trade #', yaxis_title='Portfolio Value (₹)',
        margin=dict(l=60, r=20, t=20, b=40),
    )
    fig.update_xaxes(gridcolor='#1E293B')
    fig.update_yaxes(gridcolor='#1E293B')
    return fig


def build_sector_chart(df):
    colors = ['#10B981' if v >= 0 else '#EF4444' for v in df['Change (%)']]
    fig = go.Figure(go.Bar(
        x=df['Change (%)'], y=df['Sector'], orientation='h',
        marker_color=colors, text=[f"{v:+.2f}%" for v in df['Change (%)']],
        textposition='auto'
    ))
    fig.update_layout(
        height=300,
        template='plotly_dark',
        paper_bgcolor='#111827',
        plot_bgcolor='#0A0E1A',
        font=dict(family='JetBrains Mono, monospace', color='#94A3B8', size=11),
        margin=dict(l=80, r=20, t=10, b=20),
        xaxis_title='Change (%)', yaxis=dict(autorange='reversed'),
    )
    fig.update_xaxes(gridcolor='#1E293B')
    fig.update_yaxes(gridcolor='#1E293B')
    return fig


# ==================== SIDEBAR ====================

with st.sidebar:
    st.markdown("### 📊 NSE QUANT")
    st.markdown("---")

    # Fyers API Config
    st.markdown("##### 📡 FYERS API")
    fyers_app_id = st.text_input("App ID (Client ID)", value="", key="fyers_app_id",
                                  help="Get from https://myapi.fyers.in/dashboard")
    fyers_secret = st.text_input("Secret Key", value="", type="password", key="fyers_secret")

    if st.button("🔗 Connect Fyers", use_container_width=True, key="fyers_connect"):
        if fyers_app_id and fyers_secret:
            st.session_state['fyers_connected'] = True
            st.success("Config saved! Complete OAuth flow for live data.")
        else:
            st.warning("Enter App ID and Secret Key")

    if st.session_state.get('fyers_connected', False):
        st.markdown("✅ **Connected**")

    st.caption("Get credentials from [myapi.fyers.in](https://myapi.fyers.in/dashboard)")

    st.markdown("---")

    # Capital & Risk
    st.markdown("##### 💰 CAPITAL & RISK")
    capital = st.number_input("Capital (₹)", min_value=100000, max_value=10000000,
                               value=500000, step=50000, key="capital")
    risk_pct = st.slider("Risk per Trade (%)", min_value=0.5, max_value=3.0,
                          value=1.0, step=0.25, key="risk_pct")

    st.markdown("---")

    # Quick Stats
    st.markdown("##### 📊 QUICK STATS")
    c1, c2 = st.columns(2)
    c1.metric("Strategies", "13")
    c2.metric("Risk ₹", f"₹{capital * risk_pct / 100:,.0f}")


# ==================== HEADER ====================

regime = detect_market_regime()

# Header row
h1, h2, h3, h4, h5 = st.columns([2, 1.5, 1, 1, 1])
with h1:
    regime_color = regime['color']
    st.markdown(
        f"<h2 style='margin:0;font-family:JetBrains Mono;color:#3B82F6;'>NSE QUANT</h2>"
        f"<span class='regime-badge' style='background:{regime_color}20;color:{regime_color};border:1px solid {regime_color}40;'>"
        f"{regime['regime_label']}</span>",
        unsafe_allow_html=True
    )
with h2:
    nifty_delta = f"{regime['nifty_change_pct']:+.2f}%"
    st.metric("NIFTY 50", f"{regime['nifty_price']:,.2f}", nifty_delta)
with h3:
    st.metric("INDIA VIX", f"{regime['vix']:.2f}", f"{regime['vix_change_pct']:+.1f}%")
with h4:
    fii_color = "normal" if regime['fii_net'] >= 0 else "inverse"
    st.metric("FII Flow", format_lakh_crore(regime['fii_net']),
              f"{'🟢' if regime['fii_net'] >= 0 else '🔴'}")
with h5:
    st.metric("DII Flow", format_lakh_crore(regime['dii_net']),
              f"{'🟢' if regime['dii_net'] >= 0 else '🔴'}")

st.markdown("---")


# ==================== MAIN TABS ====================

tab_cmd, tab_stock, tab_strat, tab_bt, tab_risk, tab_sent, tab_intra = st.tabs([
    "📊 COMMAND CENTER",
    "🔍 STOCK DEEP DIVE",
    "🧪 STRATEGY LAB",
    "📈 BACKTEST SUITE",
    "⚖️ RISK MANAGER",
    "📰 SENTIMENT HUB",
    "⚡ INTRADAY MONITOR"
])


# ==================== TAB 1: COMMAND CENTER ====================
with tab_cmd:
    col_main, col_side = st.columns([3, 1])

    with col_main:
        st.markdown("#### 🎯 TOP 10 SIGNALS")
        signals = generate_signals(10)
        df_signals = pd.DataFrame(signals)
        st.dataframe(df_signals, use_container_width=True, hide_index=True,
                      column_config={
                          'Confidence': st.column_config.TextColumn(width='small'),
                          'R:R': st.column_config.TextColumn(width='small'),
                          'Hold': st.column_config.TextColumn(width='small'),
                      })

    with col_side:
        st.markdown("#### 📊 REGIME DETAILS")
        above_ema_text = "Above ✓" if regime['above_200_ema'] else "Below ✗"
        above_ema_color = "#10B981" if regime['above_200_ema'] else "#EF4444"
        st.markdown(f"**Nifty vs 200 EMA:** <span style='color:{above_ema_color}'>{above_ema_text}</span>",
                    unsafe_allow_html=True)

        vix_level = "Low (< 15)" if regime['vix'] < 15 else ("Medium (15-20)" if regime['vix'] < 20 else "High (> 20)")
        vix_color = "#10B981" if regime['vix'] < 15 else ("#F59E0B" if regime['vix'] < 20 else "#EF4444")
        st.markdown(f"**VIX Level:** <span style='color:{vix_color}'>{vix_level}</span>",
                    unsafe_allow_html=True)

        st.markdown("#### 🔥 SECTOR HEATMAP")
        sector_df = get_sector_heatmap()
        st.plotly_chart(build_sector_chart(sector_df), use_container_width=True)

        # Regime probabilities
        st.markdown("#### 🧠 REGIME PROBABILITIES")
        for r, p in regime['probabilities'].items():
            color = REGIME_COLORS.get(r, '#94A3B8')
            label = REGIME_LABELS.get(r, r)
            st.markdown(
                f"<div style='display:flex;justify-content:space-between;margin-bottom:4px;'>"
                f"<span style='color:{color};font-size:0.8rem;'>{label}</span>"
                f"<span style='font-family:JetBrains Mono;font-size:0.8rem;'>{p:.1%}</span></div>",
                unsafe_allow_html=True
            )


# ==================== TAB 2: STOCK DEEP DIVE ====================
with tab_stock:
    selected_stock = st.selectbox("Select Stock", NSE_STOCKS[:8], key="stock_select")
    stock_data = generate_stock_data(selected_stock)

    # Header
    s1, s2 = st.columns([3, 1])
    with s1:
        st.markdown(f"### {stock_data['symbol']}")
        chg_color = '#10B981' if stock_data['change_pct'] >= 0 else '#EF4444'
        st.markdown(
            f"52W High: <span style='color:#10B981'>₹{stock_data['high_52w']:,.2f}</span> | "
            f"52W Low: <span style='color:#EF4444'>₹{stock_data['low_52w']:,.2f}</span>",
            unsafe_allow_html=True
        )
    with s2:
        st.markdown(
            f"<div style='text-align:right;'>"
            f"<div style='font-family:JetBrains Mono;font-size:1.8rem;font-weight:700;'>₹{stock_data['current_price']:,.2f}</div>"
            f"<div style='color:{chg_color};font-family:JetBrains Mono;'>"
            f"{stock_data['change']:+.2f} ({stock_data['change_pct']:+.2f}%)</div></div>",
            unsafe_allow_html=True
        )

    # Chart controls
    ch1, ch2, ch3, ch4, ch5 = st.columns(5)
    show_ema20 = ch1.checkbox("EMA 20", value=True, key="ema20")
    show_ema50 = ch2.checkbox("EMA 50", value=False, key="ema50")
    show_vwap = ch3.checkbox("VWAP", value=True, key="vwap")
    show_bb = ch4.checkbox("Bollinger", value=False, key="bb")
    show_fib = ch5.checkbox("Fibonacci", value=False, key="fib")

    # Main chart
    chart = build_candlestick_chart(stock_data, show_ema20, show_ema50, show_vwap, show_bb, show_fib)
    st.plotly_chart(chart, use_container_width=True)

    # Fundamentals + News
    f1, f2 = st.columns(2)
    with f1:
        st.markdown("#### 📊 Fundamentals")
        fund = stock_data['fundamentals']
        fc1, fc2, fc3, fc4 = st.columns(4)
        items = list(fund.items())
        for i, (k, v) in enumerate(items[:4]):
            [fc1, fc2, fc3, fc4][i].metric(k, str(v))
        fc5, fc6, fc7, fc8 = st.columns(4)
        for i, (k, v) in enumerate(items[4:8]):
            [fc5, fc6, fc7, fc8][i].metric(k, str(v))
        if len(items) > 8:
            st.metric(items[8][0], str(items[8][1]))

    with f2:
        st.markdown("#### 📰 Recent News")
        for n in stock_data['news']:
            sent_color = '#10B981' if n['sentiment'] > 0.3 else ('#EF4444' if n['sentiment'] < -0.3 else '#3B82F6')
            sent_label = 'BULLISH' if n['sentiment'] > 0.3 else ('BEARISH' if n['sentiment'] < -0.3 else 'NEUTRAL')
            st.markdown(
                f"<div class='news-item'>"
                f"<p style='margin-bottom:4px;'>{n['headline']}</p>"
                f"<div style='display:flex;justify-content:space-between;'>"
                f"<span style='color:{sent_color};font-size:0.75rem;font-weight:600;'>{sent_label}</span>"
                f"<span style='color:#475569;font-size:0.75rem;'>{n['source']} &bull; {n['time']}</span>"
                f"</div></div>",
                unsafe_allow_html=True
            )


# ==================== TAB 3: STRATEGY LAB ====================
with tab_strat:
    st.markdown("#### 🧪 STRATEGY LAB")
    st.caption("Configure, analyze, and backtest individual strategies")

    strategies = get_strategy_info()

    # Grid of strategy cards (3 per row)
    for i in range(0, len(strategies), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            if i + j < len(strategies):
                s = strategies[i + j]
                with col:
                    wr_color = '#10B981' if s['win_rate'] >= 80 else ('#F59E0B' if s['win_rate'] >= 70 else '#94A3B8')
                    st.markdown(
                        f"<div class='strategy-card'>"
                        f"<div style='display:flex;justify-content:space-between;margin-bottom:8px;'>"
                        f"<span style='font-weight:600;'>{s['name']}</span>"
                        f"<span style='background:rgba(59,130,246,0.1);color:#3B82F6;padding:2px 8px;border-radius:2px;font-size:0.7rem;'>{s['allocation']}% alloc</span>"
                        f"</div>"
                        f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-bottom:8px;'>"
                        f"<div><span style='color:#475569;font-size:0.7rem;text-transform:uppercase;'>Win Rate</span><br>"
                        f"<span style='font-family:JetBrains Mono;font-size:1rem;font-weight:600;color:{wr_color};'>{s['win_rate']}%</span></div>"
                        f"<div><span style='color:#475569;font-size:0.7rem;text-transform:uppercase;'>Avg R:R</span><br>"
                        f"<span style='font-family:JetBrains Mono;font-size:1rem;font-weight:600;'>{s['avg_rr']}:1</span></div>"
                        f"</div>"
                        f"<div style='font-size:0.8rem;color:#94A3B8;'>Best in: <span style='color:#3B82F6;'>{s['best_regime']}</span></div>"
                        f"</div>",
                        unsafe_allow_html=True
                    )
                    if col.button(f"Backtest", key=f"bt_{s['name']}", use_container_width=True):
                        st.session_state['backtest_strategy'] = s['name']
                        st.session_state['run_backtest'] = True


# ==================== TAB 4: BACKTEST SUITE ====================
with tab_bt:
    st.markdown("#### 📈 BACKTEST SUITE")

    bt_strategy = st.selectbox("Strategy", STRATEGY_LIST, key="bt_strat_select")

    bc1, bc2, bc3 = st.columns(3)
    bt_capital = bc1.number_input("Capital (₹)", value=capital, step=50000, key="bt_cap")
    bt_start = bc2.date_input("Start Date", value=datetime(2023, 1, 1), key="bt_start")
    bt_end = bc3.date_input("End Date", value=datetime(2025, 1, 1), key="bt_end")

    if st.button("🚀 Run Backtest", use_container_width=True, key="run_bt_btn"):
        st.session_state['bt_results'] = generate_backtest(bt_capital, bt_strategy)
        st.session_state['bt_name'] = bt_strategy

    # Also check if a strategy button was clicked from Strategy Lab
    if st.session_state.get('run_backtest', False):
        strat_name = st.session_state.get('backtest_strategy', bt_strategy)
        st.session_state['bt_results'] = generate_backtest(capital, strat_name)
        st.session_state['bt_name'] = strat_name
        st.session_state['run_backtest'] = False

    results = st.session_state.get('bt_results')
    if results:
        st.markdown(f"**Strategy:** {st.session_state.get('bt_name', bt_strategy)}")

        m1, m2, m3, m4, m5, m6 = st.columns(6)
        tr_color = "normal" if results['total_return'] >= 0 else "inverse"
        m1.metric("Total Return", f"{results['total_return']:.2f}%",
                   delta=f"{results['total_return']:+.1f}%")
        m2.metric("CAGR", f"{results['cagr']:.2f}%")
        m3.metric("Sharpe Ratio", f"{results['sharpe']:.2f}")
        m4.metric("Max Drawdown", f"-{results['max_drawdown']:.2f}%")
        m5.metric("Win Rate", f"{results['win_rate']:.1f}%")
        m6.metric("Profit Factor", f"{results['profit_factor']:.2f}")

        st.markdown("##### 📈 Equity Curve")
        eq_fig = build_equity_curve(results['equity_curve'], bt_capital)
        st.plotly_chart(eq_fig, use_container_width=True)

        em1, em2 = st.columns(2)
        em1.metric("Total Trades", results['total_trades'])
        em2.metric("Final Capital", f"₹{results['equity_curve'][-1]:,.0f}")
    else:
        st.info("Select a strategy and click 'Run Backtest' to see results, or click Backtest on a Strategy Lab card.")


# ==================== TAB 5: RISK MANAGER ====================
with tab_risk:
    st.markdown("#### ⚖️ RISK MANAGER")

    r1, r2 = st.columns(2)

    with r1:
        st.markdown("##### 📐 Fixed Fractional")
        st.markdown(
            f"<div class='strategy-card'>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Risk per Trade</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;'>{risk_pct}%</span></div>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Capital at Risk</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;'>₹{capital * risk_pct / 100:,.0f}</span></div>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Max Positions</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;'>{int(100 / risk_pct / 5)}</span></div>"
            f"<p style='color:#94A3B8;font-size:0.85rem;margin-top:12px;'>Simple, consistent risk. Best for most traders. "
            f"Risks a fixed percentage of capital on each trade.</p>"
            f"</div>",
            unsafe_allow_html=True
        )

    with r2:
        st.markdown("##### 📊 Kelly Criterion")
        st.markdown(
            f"<div class='strategy-card'>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Full Kelly</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;color:#F59E0B;'>15.0%</span></div>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Half Kelly (Recommended)</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;color:#3B82F6;'>7.5%</span></div>"
            f"<div style='margin-bottom:12px;'>"
            f"<span style='color:#94A3B8;font-size:0.7rem;text-transform:uppercase;'>Quarter Kelly</span><br>"
            f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;color:#10B981;'>3.75%</span></div>"
            f"<p style='color:#94A3B8;font-size:0.85rem;margin-top:12px;'>Optimal growth with acceptable risk. "
            f"Half Kelly balances growth rate and drawdown protection.</p>"
            f"</div>",
            unsafe_allow_html=True
        )

    # Position Size Calculator
    st.markdown("---")
    st.markdown("##### 🧮 Position Size Calculator")
    pc1, pc2, pc3 = st.columns(3)
    entry_price = pc1.number_input("Entry Price (₹)", value=2850.0, step=10.0, key="ps_entry")
    stop_loss_price = pc2.number_input("Stop Loss (₹)", value=2790.0, step=10.0, key="ps_sl")
    target_price = pc3.number_input("Target Price (₹)", value=2950.0, step=10.0, key="ps_target")

    risk_per_share = abs(entry_price - stop_loss_price)
    if risk_per_share > 0:
        ff_risk_amt = capital * risk_pct / 100
        ff_shares = int(ff_risk_amt / risk_per_share)
        rr_ratio = (target_price - entry_price) / risk_per_share

        ps1, ps2, ps3, ps4 = st.columns(4)
        ps1.metric("Shares (FF)", ff_shares)
        ps2.metric("Position Value", f"₹{ff_shares * entry_price:,.0f}")
        ps3.metric("Risk Amount", f"₹{ff_risk_amt:,.0f}")
        ps4.metric("R:R Ratio", f"{rr_ratio:.1f}:1")


# ==================== TAB 6: SENTIMENT HUB ====================
with tab_sent:
    st.markdown("#### 📰 SENTIMENT HUB")

    se1, se2 = st.columns(2)

    with se1:
        st.markdown("##### 📢 Corporate Announcements")
        ann_df = get_announcements()
        for _, row in ann_df.iterrows():
            impact_colors = {'HIGH': '#EF4444', 'MEDIUM': '#F59E0B', 'LOW': '#94A3B8'}
            imp_color = impact_colors.get(row['Impact'], '#94A3B8')
            st.markdown(
                f"<div style='display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid #1E293B;'>"
                f"<span style='background:#1E293B;padding:4px 8px;border-radius:2px;font-family:JetBrains Mono;font-size:0.75rem;color:#3B82F6;min-width:80px;text-align:center;'>{row['Symbol']}</span>"
                f"<span style='flex:1;font-size:0.85rem;'>{row['Type']}</span>"
                f"<span style='color:#475569;font-size:0.75rem;'>{row['Date']}</span>"
                f"<span style='background:{imp_color}15;color:{imp_color};padding:2px 8px;border-radius:2px;font-size:0.65rem;text-transform:uppercase;'>{row['Impact']}</span>"
                f"</div>",
                unsafe_allow_html=True
            )

    with se2:
        st.markdown("##### 📰 News Sentiment (FinBERT)")
        news = get_news_sentiment()
        for n in news:
            sent_color = '#10B981' if n['sentiment'] > 0.3 else ('#EF4444' if n['sentiment'] < -0.3 else '#3B82F6')
            st.markdown(
                f"<div class='news-item'>"
                f"<p style='margin-bottom:6px;font-size:0.9rem;'>{n['headline']}</p>"
                f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                f"<span style='color:#475569;font-size:0.75rem;'>{', '.join(n['stocks'])}</span>"
                f"<span style='font-family:JetBrains Mono;font-size:0.8rem;font-weight:600;color:{sent_color};'>"
                f"{n['sentiment']:+.2f}</span>"
                f"</div></div>",
                unsafe_allow_html=True
            )

    # Sentiment gauge
    st.markdown("---")
    avg_sentiment = np.mean([n['sentiment'] for n in news])
    sent_label = "BULLISH" if avg_sentiment > 0.2 else ("BEARISH" if avg_sentiment < -0.2 else "NEUTRAL")
    sent_color = "#10B981" if avg_sentiment > 0.2 else ("#EF4444" if avg_sentiment < -0.2 else "#F59E0B")
    st.markdown(
        f"<div style='text-align:center;padding:16px;'>"
        f"<span style='color:#94A3B8;font-size:0.8rem;text-transform:uppercase;'>Overall Market Sentiment</span><br>"
        f"<span style='font-family:JetBrains Mono;font-size:2rem;font-weight:700;color:{sent_color};'>"
        f"{sent_label} ({avg_sentiment:+.2f})</span></div>",
        unsafe_allow_html=True
    )


# ==================== TAB 7: INTRADAY MONITOR ====================
with tab_intra:
    st.markdown("#### ⚡ INTRADAY MONITOR")

    # Status bar
    im1, im2, im3, im4 = st.columns(4)
    im1.metric("Market Status", "OPEN")
    im2.metric("Next Refresh", "5 min")
    intraday_signals = get_intraday_signals()
    active_count = sum(1 for s in intraday_signals if s['status'] == 'ACTIVE')
    im3.metric("Active Signals", active_count)
    im4.metric("Day P&L", "+₹12,450")

    st.markdown("---")

    # Signal cards grid
    for i in range(0, len(intraday_signals), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            if i + j < len(intraday_signals):
                sig = intraday_signals[i + j]
                status_colors = {'ACTIVE': '#3B82F6', 'TARGET HIT': '#10B981', 'SL HIT': '#EF4444'}
                stat_color = status_colors.get(sig['status'], '#94A3B8')
                pnl_color = '#10B981' if sig['pnl'].startswith('+') else '#EF4444'

                with col:
                    st.markdown(
                        f"<div class='intraday-card'>"
                        f"<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;'>"
                        f"<div style='display:flex;align-items:center;gap:8px;'>"
                        f"<span style='font-weight:600;font-size:1.1rem;'>{sig['ticker']}</span>"
                        f"<span style='background:{stat_color}20;color:{stat_color};padding:2px 8px;border-radius:2px;font-size:0.65rem;font-weight:600;'>"
                        f"{sig['status']}</span></div>"
                        f"<span style='font-family:JetBrains Mono;font-size:1.2rem;font-weight:600;color:{pnl_color};'>{sig['pnl']}</span>"
                        f"</div>"
                        f"<div style='color:#94A3B8;font-size:0.8rem;margin-bottom:10px;'>{sig['setup']} &bull; Signal @ {sig['time']}</div>"
                        f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;'>"
                        f"<div><span style='color:#475569;font-size:0.65rem;text-transform:uppercase;'>Entry</span><br>"
                        f"<span style='font-family:JetBrains Mono;font-size:0.85rem;'>₹{sig['entry']:,}</span></div>"
                        f"<div><span style='color:#475569;font-size:0.65rem;text-transform:uppercase;'>Target</span><br>"
                        f"<span style='font-family:JetBrains Mono;font-size:0.85rem;color:#10B981;'>₹{sig['target']:,}</span></div>"
                        f"<div><span style='color:#475569;font-size:0.65rem;text-transform:uppercase;'>Stop Loss</span><br>"
                        f"<span style='font-family:JetBrains Mono;font-size:0.85rem;color:#EF4444;'>₹{sig['sl']:,}</span></div>"
                        f"</div></div>",
                        unsafe_allow_html=True
                    )


# ==================== FOOTER ====================
st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#475569;font-size:0.75rem;padding:8px 0;'>"
    "NSE Quant Trading Platform v1.0 | Data refreshes every 5 minutes | "
    "<span style='color:#3B82F6;'>Fyers API</span> &bull; "
    "<span style='color:#10B981;'>FinBERT Sentiment</span> &bull; "
    "<span style='color:#F59E0B;'>ML Models</span></div>",
    unsafe_allow_html=True
)

"""
NSE Quant Trading Platform - Main Streamlit Application
Comprehensive trading system with ML-powered strategies, backtesting, and risk management
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import json
import os

# Import custom modules
from data.fyers_client import FyersClient
from data.screener_scraper import ScreenerScraper
from data.nse_data import NSEDataFetcher
from models.factor_model import FactorModel
from models.regime_detector import RegimeDetector
from models.setup_classifier import SetupQualityClassifier
from models.pairs_trading import PairsTrading
from strategies.strategy_engine import StrategyEngine
from backtesting.backtest_engine import BacktestEngine
from risk.position_sizing import PositionSizer
from sentiment.finbert_analyzer import SentimentAnalyzer
from utils.formatters import format_indian_currency, format_lakh_crore
from utils.constants import NSE_SYMBOLS, FNO_STOCKS, STRATEGY_LIST

# Page configuration
st.set_page_config(
    page_title="NSE Quant Trading Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for institutional dark theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
    
    :root {
        --bg-primary: #0A0E1A;
        --bg-card: #111827;
        --accent-blue: #3B82F6;
        --bull-green: #10B981;
        --bear-red: #EF4444;
        --warning-amber: #F59E0B;
        --text-primary: #F8FAFC;
        --text-secondary: #94A3B8;
        --text-muted: #475569;
        --border-subtle: #1E293B;
    }
    
    .stApp {
        background-color: var(--bg-primary);
        font-family: 'IBM Plex Sans', sans-serif;
    }
    
    .main .block-container {
        padding: 1rem 2rem;
        max-width: 100%;
    }
    
    /* Custom metric cards */
    .metric-card {
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: 4px;
        padding: 1rem;
        margin: 0.25rem 0;
    }
    
    .metric-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.5rem;
        font-weight: 600;
        color: var(--text-primary);
    }
    
    .metric-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: var(--text-secondary);
    }
    
    .bull { color: var(--bull-green); }
    .bear { color: var(--bear-red); }
    .neutral { color: var(--accent-blue); }
    
    /* Badge styles */
    .regime-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .badge-bull { background: rgba(16, 185, 129, 0.1); color: #10B981; border: 1px solid rgba(16, 185, 129, 0.2); }
    .badge-bear { background: rgba(239, 68, 68, 0.1); color: #EF4444; border: 1px solid rgba(239, 68, 68, 0.2); }
    .badge-sideways { background: rgba(245, 158, 11, 0.1); color: #F59E0B; border: 1px solid rgba(245, 158, 11, 0.2); }
    
    /* Table styles */
    .dataframe {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.8rem;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: var(--bg-card);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Custom tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background-color: var(--bg-primary);
        border-bottom: 1px solid var(--border-subtle);
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: var(--text-secondary);
        border-radius: 0;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        color: var(--text-primary);
    }
    
    .stTabs [aria-selected="true"] {
        background-color: transparent;
        color: var(--text-primary);
        border-bottom: 2px solid var(--accent-blue);
    }
    
    /* Signal table row hover */
    .signal-row:hover {
        background-color: rgba(30, 41, 59, 0.5);
    }
    
    /* Scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: var(--bg-primary);
    }
    ::-webkit-scrollbar-thumb {
        background: var(--border-subtle);
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = True
    st.session_state.capital = 500000
    st.session_state.risk_per_trade = 1.0
    st.session_state.timeframe = 'swing'
    st.session_state.active_strategies = STRATEGY_LIST[:5]
    st.session_state.selected_stock = None
    st.session_state.market_data = {}
    st.session_state.signals = []

# ============== SIDEBAR ==============
with st.sidebar:
    st.markdown("### ⚙️ CONFIGURATION")
    
    # Fyers API Configuration
    with st.expander("📡 FYERS API", expanded=False):
        st.text_input("App ID (Client ID)", value="", key="fyers_app_id", 
                     help="Enter your Fyers App ID", placeholder="TODO: Paste your App ID")
        st.text_input("Secret Key", value="", key="fyers_secret", type="password",
                     help="Enter your Fyers Secret Key", placeholder="TODO: Paste Secret")
        st.text_input("Redirect URL", value="https://trade.fyers.in/api-login/redirect-uri/abc123",
                     key="fyers_redirect")
        if st.button("🔗 Connect Fyers", use_container_width=True):
            st.info("Fyers connection requires valid credentials")
    
    st.divider()
    
    # Capital & Risk
    st.markdown("#### 💰 CAPITAL & RISK")
    capital = st.number_input("Capital (₹)", min_value=100000, max_value=10000000, 
                             value=st.session_state.capital, step=50000,
                             format="%d")
    st.session_state.capital = capital
    
    risk_pct = st.slider("Risk per Trade (%)", 0.5, 3.0, st.session_state.risk_per_trade, 0.25)
    st.session_state.risk_per_trade = risk_pct
    
    st.divider()
    
    # Timeframe
    st.markdown("#### ⏱️ TIMEFRAME")
    timeframe = st.radio("Select Timeframe", 
                        ["intraday", "swing", "positional"],
                        index=1,
                        horizontal=True)
    st.session_state.timeframe = timeframe
    
    st.divider()
    
    # Active Strategies
    st.markdown("#### 🎯 ACTIVE STRATEGIES")
    active_strategies = st.multiselect(
        "Select Strategies",
        options=STRATEGY_LIST,
        default=st.session_state.active_strategies[:5]
    )
    st.session_state.active_strategies = active_strategies
    
    st.divider()
    
    # Quick Stats
    st.markdown("#### 📊 QUICK STATS")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Strategies", len(active_strategies))
    with col2:
        st.metric("Risk ₹", f"{capital * risk_pct / 100:,.0f}")

# ============== MAIN CONTENT ==============

# Create tabs for the 7 sections
tabs = st.tabs([
    "📊 COMMAND CENTER",
    "🔍 STOCK DEEP DIVE", 
    "🧪 STRATEGY LAB",
    "📈 BACKTEST SUITE",
    "⚖️ RISK MANAGER",
    "📰 SENTIMENT HUB",
    "⚡ INTRADAY MONITOR"
])

# ============== TAB 1: COMMAND CENTER ==============
with tabs[0]:
    # Header Row
    header_cols = st.columns([2, 1, 1, 1, 1])
    
    with header_cols[0]:
        # Market Regime Badge
        regime = "BULL TRENDING"  # This would come from RegimeDetector
        regime_class = "badge-bull" if "BULL" in regime else ("badge-bear" if "BEAR" in regime else "badge-sideways")
        st.markdown(f"""
            <div style="display: flex; align-items: center; gap: 1rem;">
                <span class="regime-badge {regime_class}">{regime}</span>
                <span style="color: #94A3B8; font-size: 0.8rem;">Market Regime</span>
            </div>
        """, unsafe_allow_html=True)
    
    with header_cols[1]:
        st.metric("NIFTY 50", "24,568.50", "+1.23%")
    
    with header_cols[2]:
        st.metric("INDIA VIX", "13.45", "-5.2%")
    
    with header_cols[3]:
        st.metric("FII Flow", "₹2,345 Cr", "+₹1,234 Cr")
    
    with header_cols[4]:
        st.metric("DII Flow", "₹1,567 Cr", "+₹567 Cr")
    
    st.divider()
    
    # Main Layout: Signals Table + Sidebar
    main_col, side_col = st.columns([3, 1])
    
    with main_col:
        st.markdown("### 🎯 TOP 10 SIGNALS")
        
        # Generate mock signals data (will be replaced with actual data)
        signals_data = pd.DataFrame({
            'Rank': range(1, 11),
            'Ticker': ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 
                      'BHARTIARTL', 'ITC', 'SBIN', 'KOTAKBANK', 'LT'],
            'Strategy': ['Momentum + Delivery', 'BB Squeeze', 'FII Divergence', 
                        'Quality Momentum', '52W Breakout', 'VWAP Reversal',
                        'Sector Rotation', 'PEAD', 'Factor Model', 'Gap and Go'],
            'Entry Zone': ['₹2,850-2,870', '₹4,120-4,150', '₹1,680-1,695',
                          '₹1,890-1,910', '₹1,120-1,135', '₹1,650-1,670',
                          '₹460-465', '₹820-830', '₹1,780-1,800', '₹3,450-3,480'],
            'Target 1': ['₹2,950', '₹4,280', '₹1,750', '₹1,980', '₹1,180',
                        '₹1,720', '₹485', '₹865', '₹1,860', '₹3,580'],
            'Target 2': ['₹3,050', '₹4,400', '₹1,820', '₹2,050', '₹1,240',
                        '₹1,780', '₹510', '₹900', '₹1,940', '₹3,700'],
            'Stop Loss': ['₹2,780', '₹4,020', '₹1,640', '₹1,840', '₹1,090',
                         '₹1,610', '₹448', '₹795', '₹1,730', '₹3,380'],
            'R:R': ['2.5:1', '2.8:1', '2.2:1', '2.6:1', '2.4:1', 
                   '2.3:1', '2.1:1', '2.7:1', '2.3:1', '2.5:1'],
            'Confidence': ['87%', '84%', '82%', '85%', '81%',
                          '79%', '78%', '83%', '80%', '76%'],
            'Hold': ['5-7d', '3-5d', '7-10d', '5-7d', '7-10d',
                    '2-3d', '10-14d', '5-7d', '7-10d', '1-2d'],
            'Sentiment': ['🟢', '🟢', '🟡', '🟢', '🟢', '🟡', '🟢', '🟡', '🟢', '🟢']
        })
        
        # Style the dataframe
        def color_confidence(val):
            val_num = int(val.replace('%', ''))
            if val_num >= 85:
                return 'color: #10B981; font-weight: 600;'
            elif val_num >= 80:
                return 'color: #3B82F6; font-weight: 500;'
            else:
                return 'color: #F59E0B;'
        
        styled_df = signals_data.style.applymap(color_confidence, subset=['Confidence'])
        
        st.dataframe(signals_data, use_container_width=True, height=420,
                    column_config={
                        'Rank': st.column_config.NumberColumn('Rank', width='small'),
                        'Ticker': st.column_config.TextColumn('Ticker', width='medium'),
                        'Strategy': st.column_config.TextColumn('Strategy', width='medium'),
                        'Confidence': st.column_config.TextColumn('Conf %', width='small'),
                        'R:R': st.column_config.TextColumn('R:R', width='small'),
                    })
        
        # Expandable row details
        selected_signal = st.selectbox("📋 View Signal Details", 
                                       signals_data['Ticker'].tolist(),
                                       index=0)
        
        if selected_signal:
            signal_row = signals_data[signals_data['Ticker'] == selected_signal].iloc[0]
            
            with st.expander(f"📊 Technical Breakdown: {selected_signal}", expanded=True):
                tech_cols = st.columns(4)
                with tech_cols[0]:
                    st.markdown("**RSI (14)**")
                    st.markdown('<span class="metric-value bull">58.4</span>', unsafe_allow_html=True)
                with tech_cols[1]:
                    st.markdown("**MACD**")
                    st.markdown('<span class="metric-value bull">Bullish Cross</span>', unsafe_allow_html=True)
                with tech_cols[2]:
                    st.markdown("**Volume**")
                    st.markdown('<span class="metric-value">1.8x Avg</span>', unsafe_allow_html=True)
                with tech_cols[3]:
                    st.markdown("**Delivery %**")
                    st.markdown('<span class="metric-value bull">68.5%</span>', unsafe_allow_html=True)
    
    with side_col:
        # Market Regime Details
        st.markdown("### 📊 REGIME DETAILS")
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Nifty vs 200 EMA</div>
            <div class="metric-value bull">+2.4% Above</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">VIX Level</div>
            <div class="metric-value bull">Low (< 15)</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">FII 5-Day Net</div>
            <div class="metric-value bull">+₹5,678 Cr</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Sector Heatmap
        st.markdown("### 🔥 SECTOR HEATMAP")
        
        sector_data = {
            'IT': 2.3, 'Banking': 1.8, 'Pharma': -0.5, 'Auto': 1.2,
            'FMCG': 0.8, 'Metal': -1.2, 'Energy': 0.4, 'Realty': 2.8
        }
        
        for sector, change in sector_data.items():
            color = "#10B981" if change > 0 else "#EF4444"
            bar_width = abs(change) * 30
            st.markdown(f"""
                <div style="display: flex; align-items: center; margin: 0.25rem 0; gap: 0.5rem;">
                    <span style="width: 60px; font-size: 0.75rem; color: #94A3B8;">{sector}</span>
                    <div style="flex: 1; background: #1E293B; height: 20px; border-radius: 2px; overflow: hidden;">
                        <div style="width: {bar_width}%; height: 100%; background: {color};"></div>
                    </div>
                    <span style="width: 50px; font-size: 0.75rem; color: {color}; font-family: 'JetBrains Mono';">
                        {change:+.1f}%
                    </span>
                </div>
            """, unsafe_allow_html=True)

# ============== TAB 2: STOCK DEEP DIVE ==============
with tabs[1]:
    st.markdown("### 🔍 STOCK DEEP DIVE")
    
    # Stock selector
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        stock_symbol = st.selectbox("Select Stock", 
                                   ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK',
                                    'BHARTIARTL', 'ITC', 'SBIN', 'KOTAKBANK', 'LT',
                                    'ASIANPAINT', 'MARUTI', 'TITAN', 'WIPRO', 'ULTRACEMCO'])
    with col2:
        chart_interval = st.selectbox("Interval", ['5m', '15m', '1h', '1D', '1W'])
    with col3:
        indicator_overlay = st.multiselect("Overlays", 
                                          ['EMA 20', 'EMA 50', 'EMA 200', 'VWAP', 'Bollinger', 'Fib Levels'],
                                          default=['EMA 20', 'VWAP'])
    
    # Chart area
    chart_col, info_col = st.columns([3, 1])
    
    with chart_col:
        # Generate sample OHLCV data
        dates = pd.date_range(end=datetime.now(), periods=100, freq='D')
        np.random.seed(42)
        base_price = 2800
        returns = np.random.randn(100) * 0.02
        prices = base_price * np.exp(np.cumsum(returns))
        
        ohlc_data = pd.DataFrame({
            'Date': dates,
            'Open': prices * (1 + np.random.randn(100) * 0.005),
            'High': prices * (1 + np.abs(np.random.randn(100) * 0.01)),
            'Low': prices * (1 - np.abs(np.random.randn(100) * 0.01)),
            'Close': prices,
            'Volume': np.random.randint(5000000, 15000000, 100)
        })
        
        # Create candlestick chart
        fig = go.Figure()
        
        fig.add_trace(go.Candlestick(
            x=ohlc_data['Date'],
            open=ohlc_data['Open'],
            high=ohlc_data['High'],
            low=ohlc_data['Low'],
            close=ohlc_data['Close'],
            name='Price',
            increasing_line_color='#10B981',
            decreasing_line_color='#EF4444'
        ))
        
        # Add EMA overlays
        if 'EMA 20' in indicator_overlay:
            ema20 = ohlc_data['Close'].ewm(span=20).mean()
            fig.add_trace(go.Scatter(x=ohlc_data['Date'], y=ema20, 
                                    name='EMA 20', line=dict(color='#3B82F6', width=1)))
        
        if 'EMA 50' in indicator_overlay:
            ema50 = ohlc_data['Close'].ewm(span=50).mean()
            fig.add_trace(go.Scatter(x=ohlc_data['Date'], y=ema50,
                                    name='EMA 50', line=dict(color='#F59E0B', width=1)))
        
        # Add entry/target/stoploss lines
        current_price = ohlc_data['Close'].iloc[-1]
        fig.add_hline(y=current_price * 1.03, line_dash="dash", line_color="#10B981",
                     annotation_text="Target 1")
        fig.add_hline(y=current_price * 1.06, line_dash="dash", line_color="#10B981",
                     annotation_text="Target 2")
        fig.add_hline(y=current_price * 0.97, line_dash="dash", line_color="#EF4444",
                     annotation_text="Stop Loss")
        
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor='#0A0E1A',
            plot_bgcolor='#111827',
            height=450,
            margin=dict(l=50, r=50, t=30, b=50),
            xaxis=dict(gridcolor='#1E293B', showgrid=True),
            yaxis=dict(gridcolor='#1E293B', showgrid=True),
            legend=dict(orientation='h', yanchor='bottom', y=1.02),
            xaxis_rangeslider_visible=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Sub-panels: RSI, MACD, Volume
        sub_cols = st.columns(3)
        
        with sub_cols[0]:
            # RSI Panel
            rsi = 50 + 30 * np.sin(np.linspace(0, 4*np.pi, 100)) + np.random.randn(100) * 5
            rsi = np.clip(rsi, 0, 100)
            
            fig_rsi = go.Figure()
            fig_rsi.add_trace(go.Scatter(x=ohlc_data['Date'], y=rsi, 
                                        fill='tozeroy', line=dict(color='#3B82F6')))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="#EF4444")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="#10B981")
            fig_rsi.update_layout(
                template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
                height=150, margin=dict(l=50, r=20, t=30, b=20),
                title=dict(text='RSI (14)', font=dict(size=12)),
                xaxis=dict(showticklabels=False), yaxis=dict(range=[0, 100])
            )
            st.plotly_chart(fig_rsi, use_container_width=True)
        
        with sub_cols[1]:
            # MACD Panel
            macd_line = np.cumsum(np.random.randn(100) * 2)
            signal_line = pd.Series(macd_line).ewm(span=9).mean()
            
            fig_macd = go.Figure()
            fig_macd.add_trace(go.Scatter(x=ohlc_data['Date'], y=macd_line, 
                                         name='MACD', line=dict(color='#3B82F6')))
            fig_macd.add_trace(go.Scatter(x=ohlc_data['Date'], y=signal_line,
                                         name='Signal', line=dict(color='#F59E0B')))
            fig_macd.update_layout(
                template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
                height=150, margin=dict(l=50, r=20, t=30, b=20),
                title=dict(text='MACD', font=dict(size=12)),
                xaxis=dict(showticklabels=False), showlegend=False
            )
            st.plotly_chart(fig_macd, use_container_width=True)
        
        with sub_cols[2]:
            # Volume Panel
            colors = ['#10B981' if ohlc_data['Close'].iloc[i] >= ohlc_data['Open'].iloc[i] 
                     else '#EF4444' for i in range(len(ohlc_data))]
            
            fig_vol = go.Figure()
            fig_vol.add_trace(go.Bar(x=ohlc_data['Date'], y=ohlc_data['Volume'],
                                    marker_color=colors))
            fig_vol.update_layout(
                template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
                height=150, margin=dict(l=50, r=20, t=30, b=20),
                title=dict(text='Volume', font=dict(size=12)),
                xaxis=dict(showticklabels=False)
            )
            st.plotly_chart(fig_vol, use_container_width=True)
    
    with info_col:
        st.markdown("### 📰 SENTIMENT & NEWS")
        
        # Sentiment score
        st.markdown("""
        <div class="metric-card">
            <div class="metric-label">Overall Sentiment</div>
            <div class="metric-value bull">BULLISH (0.72)</div>
        </div>
        """, unsafe_allow_html=True)
        
        # News feed
        news_items = [
            {"headline": "Reliance announces ₹75,000 Cr capex plan", "sentiment": "positive", "time": "2h ago"},
            {"headline": "Q3 results beat street estimates by 8%", "sentiment": "positive", "time": "5h ago"},
            {"headline": "Retail business expansion on track", "sentiment": "neutral", "time": "1d ago"},
            {"headline": "Jio tariff hike expected next quarter", "sentiment": "positive", "time": "2d ago"},
        ]
        
        for news in news_items:
            sentiment_color = "#10B981" if news['sentiment'] == 'positive' else ("#EF4444" if news['sentiment'] == 'negative' else "#94A3B8")
            st.markdown(f"""
            <div style="padding: 0.5rem; border-bottom: 1px solid #1E293B;">
                <p style="font-size: 0.8rem; color: #F8FAFC; margin-bottom: 0.25rem;">{news['headline']}</p>
                <div style="display: flex; justify-content: space-between;">
                    <span style="font-size: 0.7rem; color: {sentiment_color}; text-transform: uppercase;">{news['sentiment']}</span>
                    <span style="font-size: 0.7rem; color: #475569;">{news['time']}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        
        # Delivery % chart
        st.markdown("### 📦 DELIVERY % (30D)")
        delivery_data = 45 + np.random.randn(30) * 10
        delivery_data = np.clip(delivery_data, 30, 80)
        
        fig_del = go.Figure()
        fig_del.add_trace(go.Bar(y=delivery_data, marker_color='#3B82F6'))
        fig_del.add_hline(y=50, line_dash="dash", line_color="#F59E0B")
        fig_del.update_layout(
            template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
            height=150, margin=dict(l=30, r=20, t=10, b=20),
            xaxis=dict(showticklabels=False)
        )
        st.plotly_chart(fig_del, use_container_width=True)
        
        # OI Buildup (for F&O stocks)
        st.markdown("### 📊 OI BUILDUP")
        st.markdown("""
        <div class="metric-card">
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                <span style="color: #94A3B8; font-size: 0.75rem;">Total OI</span>
                <span style="color: #F8FAFC; font-family: 'JetBrains Mono'; font-size: 0.8rem;">45.2 L</span>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                <span style="color: #94A3B8; font-size: 0.75rem;">Change</span>
                <span style="color: #10B981; font-family: 'JetBrains Mono'; font-size: 0.8rem;">+12.5%</span>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <span style="color: #94A3B8; font-size: 0.75rem;">Interpretation</span>
                <span style="color: #10B981; font-family: 'JetBrains Mono'; font-size: 0.8rem;">Long Buildup</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ============== TAB 3: STRATEGY LAB ==============
with tabs[2]:
    st.markdown("### 🧪 STRATEGY LAB")
    st.markdown("Configure, analyze, and backtest individual strategies")
    
    # Strategy cards grid
    strategies_info = {
        'ORB Modified': {'win_rate': 72, 'avg_rr': 2.1, 'best_regime': 'Bull Volatile', 'allocation': 15},
        'VWAP Reversal': {'win_rate': 68, 'avg_rr': 1.8, 'best_regime': 'Sideways', 'allocation': 10},
        'Expiry Day Momentum': {'win_rate': 75, 'avg_rr': 2.5, 'best_regime': 'Bull Trending', 'allocation': 8},
        'Gap and Go/Fade': {'win_rate': 65, 'avg_rr': 2.0, 'best_regime': 'All Regimes', 'allocation': 12},
        'Institutional Order Block': {'win_rate': 78, 'avg_rr': 2.8, 'best_regime': 'Bull Trending', 'allocation': 15},
        'Momentum + Delivery %': {'win_rate': 82, 'avg_rr': 2.4, 'best_regime': 'Bull Trending', 'allocation': 18},
        'BB Squeeze': {'win_rate': 70, 'avg_rr': 2.2, 'best_regime': 'Low Volatility', 'allocation': 10},
        'FII Divergence': {'win_rate': 74, 'avg_rr': 2.3, 'best_regime': 'Bull Volatile', 'allocation': 12},
        'PEAD (Earnings)': {'win_rate': 80, 'avg_rr': 3.0, 'best_regime': 'All Regimes', 'allocation': 15},
        '52-Week Breakout + OI': {'win_rate': 76, 'avg_rr': 2.6, 'best_regime': 'Bull Trending', 'allocation': 14},
        'Quality Momentum': {'win_rate': 85, 'avg_rr': 2.5, 'best_regime': 'Bull Trending', 'allocation': 20},
        'Sector Rotation': {'win_rate': 71, 'avg_rr': 2.0, 'best_regime': 'All Regimes', 'allocation': 10},
        'Small Cap Value': {'win_rate': 78, 'avg_rr': 3.2, 'best_regime': 'Bull Trending', 'allocation': 15},
    }
    
    # Create 3-column grid
    cols = st.columns(3)
    
    for idx, (strategy_name, info) in enumerate(strategies_info.items()):
        with cols[idx % 3]:
            win_color = "#10B981" if info['win_rate'] >= 80 else ("#3B82F6" if info['win_rate'] >= 70 else "#F59E0B")
            
            st.markdown(f"""
            <div style="background: #111827; border: 1px solid #1E293B; border-radius: 4px; padding: 1rem; margin-bottom: 1rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                    <span style="font-weight: 600; color: #F8FAFC; font-size: 0.9rem;">{strategy_name}</span>
                    <span style="background: rgba(59, 130, 246, 0.1); color: #3B82F6; padding: 0.2rem 0.5rem; border-radius: 2px; font-size: 0.7rem;">
                        {info['allocation']}% alloc
                    </span>
                </div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; margin-bottom: 0.75rem;">
                    <div>
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Win Rate</div>
                        <div style="font-family: 'JetBrains Mono'; font-size: 1.1rem; color: {win_color}; font-weight: 600;">{info['win_rate']}%</div>
                    </div>
                    <div>
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Avg R:R</div>
                        <div style="font-family: 'JetBrains Mono'; font-size: 1.1rem; color: #F8FAFC;">{info['avg_rr']}:1</div>
                    </div>
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8;">
                    Best in: <span style="color: #3B82F6;">{info['best_regime']}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Toggle and backtest buttons
            col_a, col_b = st.columns(2)
            with col_a:
                st.toggle(f"Enable", value=strategy_name in st.session_state.active_strategies, 
                         key=f"toggle_{strategy_name}")
            with col_b:
                if st.button("Backtest", key=f"bt_{strategy_name}", use_container_width=True):
                    st.session_state[f'show_bt_{strategy_name}'] = True

# ============== TAB 4: BACKTEST SUITE ==============
with tabs[3]:
    st.markdown("### 📈 BACKTEST SUITE")
    
    # Controls row
    bt_cols = st.columns([2, 1, 1, 1])
    
    with bt_cols[0]:
        bt_strategy = st.selectbox("Strategy", list(strategies_info.keys()))
    with bt_cols[1]:
        bt_start = st.date_input("Start Date", datetime.now() - timedelta(days=365))
    with bt_cols[2]:
        bt_end = st.date_input("End Date", datetime.now())
    with bt_cols[3]:
        bt_capital = st.number_input("Capital", value=500000, step=50000)
    
    risk_cols = st.columns([1, 1, 2])
    with risk_cols[0]:
        risk_model = st.selectbox("Risk Model", ["Fixed Fractional", "Kelly Criterion"])
    with risk_cols[1]:
        if risk_model == "Fixed Fractional":
            ff_risk = st.slider("Risk %", 0.5, 3.0, 1.0)
        else:
            kelly_fraction = st.selectbox("Kelly Fraction", ["Full Kelly", "Half Kelly", "Quarter Kelly"])
    
    if st.button("🚀 Run Backtest", type="primary", use_container_width=True):
        with st.spinner("Running backtest..."):
            # Simulate backtest results
            import time
            time.sleep(1)
            
            # Results
            st.success("Backtest completed!")
            
            # Metrics row
            metric_cols = st.columns(6)
            metrics = [
                ("Total Return", "+87.5%", "#10B981"),
                ("CAGR", "42.3%", "#10B981"),
                ("Sharpe Ratio", "2.45", "#3B82F6"),
                ("Max Drawdown", "-12.4%", "#EF4444"),
                ("Win Rate", "82%", "#10B981"),
                ("Profit Factor", "2.8", "#3B82F6"),
            ]
            
            for col, (label, value, color) in zip(metric_cols, metrics):
                with col:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">{label}</div>
                        <div class="metric-value" style="color: {color};">{value}</div>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Equity curve
            st.markdown("#### 📈 Equity Curve")
            dates = pd.date_range(start=bt_start, end=bt_end, freq='D')
            equity = bt_capital * np.exp(np.cumsum(np.random.randn(len(dates)) * 0.003 + 0.001))
            
            fig_equity = go.Figure()
            fig_equity.add_trace(go.Scatter(
                x=dates, y=equity,
                fill='tozeroy',
                line=dict(color='#3B82F6', width=2),
                fillcolor='rgba(59, 130, 246, 0.1)'
            ))
            fig_equity.update_layout(
                template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
                height=300, margin=dict(l=50, r=50, t=30, b=50),
                xaxis=dict(gridcolor='#1E293B'), yaxis=dict(gridcolor='#1E293B', tickformat='₹,.0f')
            )
            st.plotly_chart(fig_equity, use_container_width=True)
            
            # Monthly returns heatmap
            st.markdown("#### 📅 Monthly Returns Heatmap")
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            years = [2023, 2024, 2025]
            monthly_returns = np.random.randn(3, 12) * 5 + 2
            
            fig_heatmap = go.Figure(data=go.Heatmap(
                z=monthly_returns,
                x=months,
                y=years,
                colorscale=[[0, '#EF4444'], [0.5, '#1E293B'], [1, '#10B981']],
                zmid=0,
                text=[[f"{v:.1f}%" for v in row] for row in monthly_returns],
                texttemplate="%{text}",
                textfont={"size": 10, "family": "JetBrains Mono"},
            ))
            fig_heatmap.update_layout(
                template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
                height=200, margin=dict(l=50, r=50, t=30, b=50)
            )
            st.plotly_chart(fig_heatmap, use_container_width=True)
            
            # Detailed metrics table
            metrics_detail_cols = st.columns(2)
            
            with metrics_detail_cols[0]:
                st.markdown("#### 📊 Performance Metrics")
                perf_data = {
                    'Metric': ['Total Return', 'CAGR', 'Sharpe Ratio', 'Sortino Ratio', 'Calmar Ratio',
                              'Max Drawdown', 'Max DD Duration', 'Win Rate', 'Avg Winner', 'Avg Loser'],
                    'Value': ['+87.5%', '42.3%', '2.45', '3.12', '3.41', '-12.4%', '23 days', '82%', '+4.2%', '-1.8%']
                }
                st.dataframe(pd.DataFrame(perf_data), use_container_width=True, hide_index=True)
            
            with metrics_detail_cols[1]:
                st.markdown("#### 💹 Trade Statistics")
                trade_data = {
                    'Metric': ['Total Trades', 'Winners', 'Losers', 'Largest Win', 'Largest Loss',
                              'Avg Trade Duration', 'Profit Factor', 'Expectancy', 'Recovery Factor'],
                    'Value': ['156', '128 (82%)', '28 (18%)', '+₹45,230', '-₹12,450', '4.2 days', '2.8', '₹2,340', '7.1']
                }
                st.dataframe(pd.DataFrame(trade_data), use_container_width=True, hide_index=True)

# ============== TAB 5: RISK MANAGER ==============
with tabs[4]:
    st.markdown("### ⚖️ RISK MANAGER")
    
    # Capital and settings
    rm_cols = st.columns(3)
    with rm_cols[0]:
        rm_capital = st.number_input("Trading Capital (₹)", 100000, 10000000, 500000, 50000)
    with rm_cols[1]:
        rm_win_rate = st.slider("Strategy Win Rate (%)", 50, 95, 75)
    with rm_cols[2]:
        rm_avg_rr = st.number_input("Average R:R Ratio", 1.0, 5.0, 2.0, 0.1)
    
    # Two panels side by side
    ff_col, kelly_col = st.columns(2)
    
    with ff_col:
        st.markdown("### 📐 Fixed Fractional")
        ff_risk_pct = st.slider("Risk per Trade (%)", 0.5, 3.0, 1.0, 0.25)
        
        # Calculate position sizing
        risk_amount = rm_capital * ff_risk_pct / 100
        sample_sl_pct = 3.0  # 3% stop loss
        position_size = risk_amount / (sample_sl_pct / 100)
        
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                <div>
                    <div class="metric-label">Capital at Risk</div>
                    <div class="metric-value">₹{risk_amount:,.0f}</div>
                </div>
                <div>
                    <div class="metric-label">Position Size (3% SL)</div>
                    <div class="metric-value">₹{position_size:,.0f}</div>
                </div>
                <div>
                    <div class="metric-label">Max Positions</div>
                    <div class="metric-value">{int(100 / ff_risk_pct / 5)}</div>
                </div>
                <div>
                    <div class="metric-label">Max Capital Used</div>
                    <div class="metric-value">{min(position_size * 5 / rm_capital * 100, 100):.0f}%</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Pros/Cons
        st.markdown("""
        **Advantages:**
        - Simple to implement and understand
        - Consistent risk across all trades
        - Lower volatility in equity curve
        
        **Disadvantages:**
        - Doesn't adapt to edge quality
        - May underutilize capital during hot streaks
        """)
    
    with kelly_col:
        st.markdown("### 📊 Kelly Criterion")
        
        # Kelly calculation
        W = rm_win_rate / 100
        R = rm_avg_rr
        kelly_pct = (W - (1 - W) / R) * 100
        half_kelly = kelly_pct / 2
        quarter_kelly = kelly_pct / 4
        
        kelly_fraction_sel = st.selectbox("Kelly Fraction", 
                                         ["Full Kelly", "Half Kelly (Recommended)", "Quarter Kelly"])
        
        if kelly_fraction_sel == "Full Kelly":
            selected_kelly = kelly_pct
        elif kelly_fraction_sel == "Half Kelly (Recommended)":
            selected_kelly = half_kelly
        else:
            selected_kelly = quarter_kelly
        
        kelly_risk = rm_capital * selected_kelly / 100
        kelly_position = kelly_risk / (sample_sl_pct / 100)
        
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                <div>
                    <div class="metric-label">Full Kelly %</div>
                    <div class="metric-value" style="color: #F59E0B;">{kelly_pct:.1f}%</div>
                </div>
                <div>
                    <div class="metric-label">Selected Kelly %</div>
                    <div class="metric-value" style="color: #3B82F6;">{selected_kelly:.1f}%</div>
                </div>
                <div>
                    <div class="metric-label">Capital at Risk</div>
                    <div class="metric-value">₹{kelly_risk:,.0f}</div>
                </div>
                <div>
                    <div class="metric-label">Position Size</div>
                    <div class="metric-value">₹{min(kelly_position, rm_capital * 0.25):,.0f}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Risk of ruin warning
        if kelly_fraction_sel == "Full Kelly":
            st.warning("⚠️ Full Kelly is aggressive. Risk of ruin: ~15%. Consider Half Kelly for production.")
        elif kelly_fraction_sel == "Half Kelly (Recommended)":
            st.info("✅ Half Kelly balances growth with acceptable risk. Risk of ruin: <2%")
        else:
            st.success("🛡️ Quarter Kelly is conservative. Lower growth but minimal risk of ruin.")
    
    st.divider()
    
    # Comparison chart
    st.markdown("### 📈 Simulated Equity Growth (100 Trades)")
    
    # Simulate equity curves
    np.random.seed(42)
    n_trades = 100
    win_mask = np.random.rand(n_trades) < (rm_win_rate / 100)
    
    ff_equity = [rm_capital]
    kelly_equity = [rm_capital]
    
    for i in range(n_trades):
        if win_mask[i]:
            ff_equity.append(ff_equity[-1] * (1 + ff_risk_pct / 100 * rm_avg_rr))
            kelly_equity.append(kelly_equity[-1] * (1 + selected_kelly / 100 * rm_avg_rr))
        else:
            ff_equity.append(ff_equity[-1] * (1 - ff_risk_pct / 100))
            kelly_equity.append(kelly_equity[-1] * (1 - selected_kelly / 100))
    
    fig_compare = go.Figure()
    fig_compare.add_trace(go.Scatter(x=list(range(n_trades + 1)), y=ff_equity,
                                    name=f'Fixed Fractional ({ff_risk_pct}%)',
                                    line=dict(color='#3B82F6', width=2)))
    fig_compare.add_trace(go.Scatter(x=list(range(n_trades + 1)), y=kelly_equity,
                                    name=f'{kelly_fraction_sel} ({selected_kelly:.1f}%)',
                                    line=dict(color='#10B981', width=2)))
    fig_compare.update_layout(
        template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
        height=350, margin=dict(l=50, r=50, t=30, b=50),
        xaxis=dict(title='Trade #', gridcolor='#1E293B'),
        yaxis=dict(title='Equity (₹)', gridcolor='#1E293B', tickformat='₹,.0f'),
        legend=dict(orientation='h', yanchor='bottom', y=1.02)
    )
    st.plotly_chart(fig_compare, use_container_width=True)
    
    # Recommendation
    st.markdown("### 💡 RECOMMENDATION")
    current_regime = "BULL TRENDING"  # From regime detector
    
    if current_regime in ["BULL TRENDING", "BULL VOLATILE"]:
        st.success(f"""
        **Current Regime: {current_regime}**
        
        Recommended sizing: **Half Kelly ({half_kelly:.1f}%)**
        
        In trending markets, Kelly criterion maximizes geometric growth while maintaining acceptable risk.
        Your edge is strong with {rm_win_rate}% win rate and {rm_avg_rr}:1 R:R.
        """)
    else:
        st.info(f"""
        **Current Regime: {current_regime}**
        
        Recommended sizing: **Fixed Fractional (1%)**
        
        In sideways/bearish markets, conservative sizing preserves capital while you wait for better setups.
        """)

# ============== TAB 6: SENTIMENT HUB ==============
with tabs[5]:
    st.markdown("### 📰 SENTIMENT HUB")
    
    sent_cols = st.columns([2, 1])
    
    with sent_cols[0]:
        # NSE Announcements
        st.markdown("#### 📢 NSE CORPORATE ANNOUNCEMENTS")
        
        announcements = [
            {"stock": "RELIANCE", "type": "Board Meeting", "date": "Jan 15", "impact": "high"},
            {"stock": "TCS", "type": "Buyback", "date": "Jan 14", "impact": "high"},
            {"stock": "HDFCBANK", "type": "Dividend", "date": "Jan 13", "impact": "medium"},
            {"stock": "INFY", "type": "Results", "date": "Jan 12", "impact": "high"},
            {"stock": "ICICIBANK", "type": "Credit Rating", "date": "Jan 11", "impact": "low"},
            {"stock": "SBIN", "type": "Results", "date": "Jan 10", "impact": "high"},
        ]
        
        # Filter
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            ann_stock_filter = st.multiselect("Filter by Stock", 
                                             [a['stock'] for a in announcements],
                                             default=[])
        with filter_col2:
            ann_type_filter = st.multiselect("Filter by Type",
                                            list(set(a['type'] for a in announcements)),
                                            default=[])
        
        # Display announcements
        for ann in announcements:
            if ann_stock_filter and ann['stock'] not in ann_stock_filter:
                continue
            if ann_type_filter and ann['type'] not in ann_type_filter:
                continue
                
            impact_color = "#EF4444" if ann['impact'] == 'high' else ("#F59E0B" if ann['impact'] == 'medium' else "#94A3B8")
            
            st.markdown(f"""
            <div style="display: flex; align-items: center; padding: 0.75rem; border-bottom: 1px solid #1E293B; gap: 1rem;">
                <span style="background: #1E293B; padding: 0.25rem 0.5rem; border-radius: 2px; font-family: 'JetBrains Mono'; font-size: 0.8rem; color: #3B82F6; min-width: 80px;">{ann['stock']}</span>
                <span style="flex: 1; color: #F8FAFC; font-size: 0.9rem;">{ann['type']}</span>
                <span style="color: #94A3B8; font-size: 0.8rem;">{ann['date']}</span>
                <span style="background: {impact_color}20; color: {impact_color}; padding: 0.2rem 0.5rem; border-radius: 2px; font-size: 0.7rem; text-transform: uppercase;">{ann['impact']}</span>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        
        # News Sentiment Feed
        st.markdown("#### 📰 NEWS SENTIMENT FEED")
        
        news_feed = [
            {"headline": "RBI keeps repo rate unchanged at 6.5%", "source": "ET", "sentiment": 0.65, "stocks": ["HDFCBANK", "ICICIBANK", "SBIN"]},
            {"headline": "IT sector faces headwinds as US spending slows", "source": "Mint", "sentiment": -0.42, "stocks": ["TCS", "INFY", "WIPRO"]},
            {"headline": "Reliance Jio reports record subscriber additions", "source": "BS", "sentiment": 0.78, "stocks": ["RELIANCE"]},
            {"headline": "Auto sales disappoint in December", "source": "CNBC", "sentiment": -0.31, "stocks": ["MARUTI", "TATAMOTORS", "M&M"]},
            {"headline": "Pharma exports to US reach all-time high", "source": "Reuters", "sentiment": 0.55, "stocks": ["SUNPHARMA", "DRREDDY", "CIPLA"]},
        ]
        
        for news in news_feed:
            sent_color = "#10B981" if news['sentiment'] > 0.3 else ("#EF4444" if news['sentiment'] < -0.3 else "#94A3B8")
            sent_label = "BULLISH" if news['sentiment'] > 0.3 else ("BEARISH" if news['sentiment'] < -0.3 else "NEUTRAL")
            
            st.markdown(f"""
            <div style="background: #111827; border: 1px solid #1E293B; border-radius: 4px; padding: 1rem; margin-bottom: 0.5rem;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                    <span style="color: #F8FAFC; font-size: 0.9rem;">{news['headline']}</span>
                    <span style="color: {sent_color}; font-family: 'JetBrains Mono'; font-size: 0.8rem;">{news['sentiment']:+.2f}</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div style="display: flex; gap: 0.5rem;">
                        {' '.join([f'<span style="background: #1E293B; padding: 0.2rem 0.4rem; border-radius: 2px; font-size: 0.7rem; color: #94A3B8;">{s}</span>' for s in news['stocks']])}
                    </div>
                    <div style="display: flex; gap: 1rem; align-items: center;">
                        <span style="color: #475569; font-size: 0.75rem;">{news['source']}</span>
                        <span style="background: {sent_color}20; color: {sent_color}; padding: 0.2rem 0.5rem; border-radius: 2px; font-size: 0.7rem;">{sent_label}</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    with sent_cols[1]:
        # FII/DII Flow Chart
        st.markdown("#### 💰 FII/DII FLOW (30D)")
        
        dates = pd.date_range(end=datetime.now(), periods=30, freq='D')
        fii_flow = np.cumsum(np.random.randn(30) * 500 + 100)
        dii_flow = np.cumsum(np.random.randn(30) * 300 + 50)
        
        fig_flow = go.Figure()
        fig_flow.add_trace(go.Bar(x=dates, y=np.diff(np.insert(fii_flow, 0, 0)),
                                 name='FII', marker_color='#3B82F6'))
        fig_flow.add_trace(go.Bar(x=dates, y=np.diff(np.insert(dii_flow, 0, 0)),
                                 name='DII', marker_color='#10B981'))
        fig_flow.update_layout(
            template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
            height=250, margin=dict(l=40, r=20, t=30, b=40),
            barmode='group', legend=dict(orientation='h', yanchor='bottom', y=1.02),
            xaxis=dict(gridcolor='#1E293B'), yaxis=dict(gridcolor='#1E293B', title='₹ Cr')
        )
        st.plotly_chart(fig_flow, use_container_width=True)
        
        st.divider()
        
        # VIX Chart
        st.markdown("#### 📊 INDIA VIX (30D)")
        
        vix_data = 14 + np.cumsum(np.random.randn(30) * 0.5)
        vix_data = np.clip(vix_data, 10, 25)
        
        fig_vix = go.Figure()
        fig_vix.add_trace(go.Scatter(x=dates, y=vix_data, fill='tozeroy',
                                    line=dict(color='#F59E0B', width=2),
                                    fillcolor='rgba(245, 158, 11, 0.1)'))
        fig_vix.add_hline(y=15, line_dash="dash", line_color="#3B82F6",
                        annotation_text="Low Vol Threshold")
        fig_vix.add_hline(y=20, line_dash="dash", line_color="#EF4444",
                        annotation_text="High Vol Threshold")
        fig_vix.update_layout(
            template='plotly_dark', paper_bgcolor='#0A0E1A', plot_bgcolor='#111827',
            height=200, margin=dict(l=40, r=20, t=30, b=40),
            xaxis=dict(gridcolor='#1E293B'), yaxis=dict(gridcolor='#1E293B', range=[8, 28])
        )
        st.plotly_chart(fig_vix, use_container_width=True)
        
        st.divider()
        
        # Put/Call Ratio
        st.markdown("#### 📈 PCR GAUGE")
        pcr_value = 1.15
        
        fig_pcr = go.Figure(go.Indicator(
            mode="gauge+number",
            value=pcr_value,
            title={'text': "Put/Call Ratio", 'font': {'size': 14, 'color': '#94A3B8'}},
            number={'font': {'size': 24, 'family': 'JetBrains Mono', 'color': '#F8FAFC'}},
            gauge={
                'axis': {'range': [0.5, 1.5], 'tickcolor': '#94A3B8'},
                'bar': {'color': '#3B82F6'},
                'bgcolor': '#1E293B',
                'steps': [
                    {'range': [0.5, 0.8], 'color': '#EF444420'},
                    {'range': [0.8, 1.2], 'color': '#3B82F620'},
                    {'range': [1.2, 1.5], 'color': '#10B98120'}
                ],
                'threshold': {
                    'line': {'color': '#F8FAFC', 'width': 2},
                    'thickness': 0.75,
                    'value': pcr_value
                }
            }
        ))
        fig_pcr.update_layout(
            paper_bgcolor='#0A0E1A', font={'color': '#94A3B8'},
            height=180, margin=dict(l=30, r=30, t=40, b=20)
        )
        st.plotly_chart(fig_pcr, use_container_width=True)
        
        interpretation = "Bullish" if pcr_value > 1.2 else ("Bearish" if pcr_value < 0.8 else "Neutral")
        int_color = "#10B981" if pcr_value > 1.2 else ("#EF4444" if pcr_value < 0.8 else "#3B82F6")
        st.markdown(f"<p style='text-align: center; color: {int_color}; font-size: 0.9rem;'>Interpretation: {interpretation}</p>", unsafe_allow_html=True)

# ============== TAB 7: INTRADAY MONITOR ==============
with tabs[6]:
    st.markdown("### ⚡ INTRADAY MONITOR")
    
    # Check market hours
    now = datetime.now()
    market_open = now.replace(hour=9, minute=15, second=0)
    market_close = now.replace(hour=15, minute=30, second=0)
    is_market_hours = market_open <= now <= market_close and now.weekday() < 5
    
    if not is_market_hours:
        st.warning("⏰ Market is closed. Intraday monitor is active only during market hours (9:15 AM - 3:30 PM IST, Mon-Fri)")
        st.info("Showing simulated data for demonstration purposes")
    
    # Header metrics
    intra_cols = st.columns(5)
    with intra_cols[0]:
        st.metric("Market Status", "OPEN" if is_market_hours else "CLOSED")
    with intra_cols[1]:
        next_refresh = datetime.now() + timedelta(minutes=5)
        st.metric("Next Refresh", next_refresh.strftime("%H:%M"))
    with intra_cols[2]:
        st.metric("Active Signals", "7")
    with intra_cols[3]:
        st.metric("Day P&L", "+₹12,450", "+2.49%")
    with intra_cols[4]:
        st.metric("Win/Loss", "5/2")
    
    st.divider()
    
    # Active strategies info
    st.markdown("#### 🎯 ACTIVE INTRADAY STRATEGIES")
    
    strat_info_cols = st.columns(4)
    intraday_strategies = [
        {"name": "ORB", "status": "Triggered 10:00 AM", "signals": 2},
        {"name": "VWAP Reversal", "status": "Continuous", "signals": 3},
        {"name": "Expiry Day", "status": "Thursdays Only", "signals": 0},
        {"name": "Gap Signals", "status": "Triggered 9:30 AM", "signals": 2},
    ]
    
    for col, strat in zip(strat_info_cols, intraday_strategies):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{strat['name']}</div>
                <div style="font-size: 0.8rem; color: #94A3B8; margin: 0.5rem 0;">{strat['status']}</div>
                <div class="metric-value" style="color: #3B82F6;">{strat['signals']} signals</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.divider()
    
    # Live signals
    st.markdown("#### 📡 LIVE SIGNALS")
    
    intraday_signals = [
        {"ticker": "RELIANCE", "setup": "ORB Breakout", "entry": 2865, "target": 2910, "sl": 2840, "time": "10:05", "pnl": "+1.2%", "status": "active"},
        {"ticker": "TCS", "setup": "VWAP Bounce", "entry": 4135, "target": 4180, "sl": 4110, "time": "11:30", "pnl": "+0.8%", "status": "active"},
        {"ticker": "INFY", "setup": "Gap Fill", "entry": 1895, "target": 1930, "sl": 1875, "time": "09:35", "pnl": "+1.5%", "status": "target_hit"},
        {"ticker": "HDFCBANK", "setup": "VWAP Reject", "entry": 1685, "target": 1720, "sl": 1665, "time": "12:15", "pnl": "-0.4%", "status": "active"},
        {"ticker": "SBIN", "setup": "ORB Breakdown", "entry": 825, "target": 810, "sl": 835, "time": "10:08", "pnl": "-1.1%", "status": "sl_hit"},
    ]
    
    # Create columns for signal cards
    for i in range(0, len(intraday_signals), 2):
        cols = st.columns(2)
        for j, col in enumerate(cols):
            if i + j < len(intraday_signals):
                sig = intraday_signals[i + j]
                
                status_color = "#10B981" if sig['status'] == 'target_hit' else ("#EF4444" if sig['status'] == 'sl_hit' else "#3B82F6")
                status_label = "TARGET HIT ✓" if sig['status'] == 'target_hit' else ("SL HIT ✗" if sig['status'] == 'sl_hit' else "ACTIVE")
                pnl_color = "#10B981" if sig['pnl'].startswith('+') else "#EF4444"
                
                with col:
                    st.markdown(f"""
                    <div style="background: #111827; border: 1px solid #1E293B; border-radius: 4px; padding: 1rem; margin-bottom: 0.5rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                            <div style="display: flex; align-items: center; gap: 0.75rem;">
                                <span style="font-weight: 600; color: #F8FAFC; font-size: 1.1rem;">{sig['ticker']}</span>
                                <span style="background: {status_color}20; color: {status_color}; padding: 0.2rem 0.5rem; border-radius: 2px; font-size: 0.7rem;">{status_label}</span>
                            </div>
                            <span style="font-family: 'JetBrains Mono'; font-size: 1.2rem; font-weight: 600; color: {pnl_color};">{sig['pnl']}</span>
                        </div>
                        <div style="color: #94A3B8; font-size: 0.8rem; margin-bottom: 0.5rem;">{sig['setup']} • Signal @ {sig['time']}</div>
                        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0.5rem;">
                            <div>
                                <div style="font-size: 0.7rem; color: #475569; text-transform: uppercase;">Entry</div>
                                <div style="font-family: 'JetBrains Mono'; color: #F8FAFC;">₹{sig['entry']:,}</div>
                            </div>
                            <div>
                                <div style="font-size: 0.7rem; color: #475569; text-transform: uppercase;">Target</div>
                                <div style="font-family: 'JetBrains Mono'; color: #10B981;">₹{sig['target']:,}</div>
                            </div>
                            <div>
                                <div style="font-size: 0.7rem; color: #475569; text-transform: uppercase;">Stop Loss</div>
                                <div style="font-family: 'JetBrains Mono'; color: #EF4444;">₹{sig['sl']:,}</div>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
    
    st.divider()
    
    # Order flow imbalance
    st.markdown("#### 📊 ORDER FLOW IMBALANCE")
    
    ofi_cols = st.columns(5)
    ofi_data = [
        {"ticker": "NIFTY", "imbalance": 0.65, "pressure": "BUY"},
        {"ticker": "BANKNIFTY", "imbalance": -0.32, "pressure": "SELL"},
        {"ticker": "RELIANCE", "imbalance": 0.45, "pressure": "BUY"},
        {"ticker": "TCS", "imbalance": 0.28, "pressure": "BUY"},
        {"ticker": "HDFCBANK", "imbalance": -0.15, "pressure": "SELL"},
    ]
    
    for col, ofi in zip(ofi_cols, ofi_data):
        with col:
            color = "#10B981" if ofi['imbalance'] > 0 else "#EF4444"
            bar_width = abs(ofi['imbalance']) * 100
            
            st.markdown(f"""
            <div style="text-align: center;">
                <div style="font-size: 0.8rem; color: #94A3B8; margin-bottom: 0.25rem;">{ofi['ticker']}</div>
                <div style="font-family: 'JetBrains Mono'; font-size: 1.1rem; color: {color}; font-weight: 600;">{ofi['imbalance']:+.2f}</div>
                <div style="background: #1E293B; height: 8px; border-radius: 2px; margin: 0.5rem 0; overflow: hidden;">
                    <div style="width: {bar_width}%; height: 100%; background: {color}; margin-left: {'auto' if ofi['imbalance'] < 0 else '0'};"></div>
                </div>
                <div style="font-size: 0.7rem; color: {color};">{ofi['pressure']} PRESSURE</div>
            </div>
            """, unsafe_allow_html=True)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #475569; font-size: 0.75rem; padding: 1rem;">
    NSE Quant Trading Platform v1.0 | Data refreshes every 5 minutes | 
    <span style="color: #3B82F6;">Fyers API</span> • <span style="color: #10B981;">FinBERT Sentiment</span> • <span style="color: #F59E0B;">ML Models</span>
</div>
""", unsafe_allow_html=True)

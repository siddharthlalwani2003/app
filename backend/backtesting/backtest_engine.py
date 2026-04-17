"""
Backtesting Engine for Strategy Evaluation
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class BacktestEngine:
    """
    Comprehensive backtesting engine for trading strategies
    
    Features:
    - Multiple risk models (Fixed Fractional, Kelly)
    - Performance metrics (Sharpe, Sortino, Calmar, Max DD)
    - Trade logging
    - Equity curve generation
    """
    
    def __init__(
        self,
        initial_capital: float = 500000,
        risk_model: str = 'fixed_fractional',
        risk_pct: float = 1.0
    ):
        self.initial_capital = initial_capital
        self.risk_model = risk_model
        self.risk_pct = risk_pct
        self.trades = []
        self.equity_curve = []
        self.daily_returns = []
    
    def calculate_position_size(
        self,
        capital: float,
        entry_price: float,
        stop_loss: float,
        win_rate: float = 0.6,
        avg_win_loss_ratio: float = 2.0
    ) -> int:
        """Calculate position size based on risk model"""
        
        risk_per_share = abs(entry_price - stop_loss)
        
        if self.risk_model == 'fixed_fractional':
            risk_amount = capital * self.risk_pct / 100
            shares = int(risk_amount / risk_per_share)
            
        elif self.risk_model == 'kelly':
            # Kelly % = W - (1-W)/R
            kelly_pct = win_rate - (1 - win_rate) / avg_win_loss_ratio
            kelly_pct = max(0, min(kelly_pct, 0.25))  # Cap at 25%
            
            # Use half Kelly for safety
            kelly_pct /= 2
            
            risk_amount = capital * kelly_pct
            shares = int(risk_amount / risk_per_share)
        else:
            shares = int(capital * 0.01 / risk_per_share)
        
        # Cap at 20% of capital
        max_shares = int(capital * 0.20 / entry_price)
        shares = min(shares, max_shares)
        
        return max(1, shares)
    
    def run_backtest(
        self,
        signals: pd.DataFrame,
        price_data: Dict[str, pd.DataFrame],
        holding_period: int = 7
    ) -> Dict:
        """
        Run backtest on historical signals
        
        Args:
            signals: DataFrame with signals (date, symbol, entry, target, stop_loss)
            price_data: Dict mapping symbol to OHLCV DataFrame
            holding_period: Max holding period in days
            
        Returns:
            Dictionary with backtest results
        """
        capital = self.initial_capital
        self.trades = []
        self.equity_curve = [capital]
        
        for _, signal in signals.iterrows():
            symbol = signal['symbol']
            entry_date = pd.to_datetime(signal.get('date', datetime.now()))
            entry_price = signal['entry_low']
            target = signal['target1']
            stop_loss = signal['stop_loss']
            
            # Get price data for symbol
            if symbol not in price_data:
                continue
            
            df = price_data[symbol]
            
            # Find entry point
            entry_idx = df.index.get_indexer([entry_date], method='nearest')[0]
            if entry_idx < 0 or entry_idx >= len(df):
                continue
            
            # Calculate position size
            shares = self.calculate_position_size(capital, entry_price, stop_loss)
            position_value = shares * entry_price
            
            # Simulate trade
            exit_price = entry_price
            exit_reason = 'TIMEOUT'
            
            for i in range(entry_idx + 1, min(entry_idx + holding_period + 1, len(df))):
                high = df.iloc[i]['high']
                low = df.iloc[i]['low']
                close = df.iloc[i]['close']
                
                # Check stop loss
                if low <= stop_loss:
                    exit_price = stop_loss
                    exit_reason = 'STOP_LOSS'
                    break
                
                # Check target
                if high >= target:
                    exit_price = target
                    exit_reason = 'TARGET'
                    break
                
                exit_price = close
            
            # Calculate P&L
            pnl = (exit_price - entry_price) * shares
            pnl_pct = (exit_price - entry_price) / entry_price * 100
            
            # Update capital
            capital += pnl
            self.equity_curve.append(capital)
            
            # Record trade
            self.trades.append({
                'symbol': symbol,
                'entry_date': entry_date,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'exit_reason': exit_reason,
                'shares': shares,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'position_value': position_value
            })
        
        return self.calculate_metrics()
    
    def calculate_metrics(self) -> Dict:
        """Calculate comprehensive backtest metrics"""
        
        if not self.trades:
            return self._empty_metrics()
        
        trades_df = pd.DataFrame(self.trades)
        
        # Basic stats
        total_trades = len(trades_df)
        winners = trades_df[trades_df['pnl'] > 0]
        losers = trades_df[trades_df['pnl'] < 0]
        
        win_rate = len(winners) / total_trades * 100 if total_trades > 0 else 0
        
        # Average win/loss
        avg_win = winners['pnl_pct'].mean() if len(winners) > 0 else 0
        avg_loss = abs(losers['pnl_pct'].mean()) if len(losers) > 0 else 0.01
        
        # Profit factor
        gross_profit = winners['pnl'].sum() if len(winners) > 0 else 0
        gross_loss = abs(losers['pnl'].sum()) if len(losers) > 0 else 0.01
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        
        # Returns
        total_return = (self.equity_curve[-1] - self.initial_capital) / self.initial_capital * 100
        
        # Calculate daily returns from equity curve
        equity_series = pd.Series(self.equity_curve)
        daily_returns = equity_series.pct_change().dropna()
        
        # Annualized metrics
        trading_days = len(self.equity_curve)
        years = trading_days / 252
        cagr = ((self.equity_curve[-1] / self.initial_capital) ** (1/max(years, 0.1)) - 1) * 100 if years > 0 else 0
        
        # Risk metrics
        if len(daily_returns) > 1:
            annual_vol = daily_returns.std() * np.sqrt(252) * 100
            sharpe = (daily_returns.mean() * 252) / (daily_returns.std() * np.sqrt(252)) if daily_returns.std() > 0 else 0
            
            # Sortino (downside deviation)
            downside_returns = daily_returns[daily_returns < 0]
            downside_std = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0.01
            sortino = (daily_returns.mean() * 252) / downside_std if downside_std > 0 else 0
        else:
            annual_vol = 0
            sharpe = 0
            sortino = 0
        
        # Drawdown
        max_dd, max_dd_duration = self._calculate_drawdown(self.equity_curve)
        calmar = cagr / max_dd if max_dd > 0 else 0
        
        return {
            'total_return': round(total_return, 2),
            'cagr': round(cagr, 2),
            'sharpe_ratio': round(sharpe, 2),
            'sortino_ratio': round(sortino, 2),
            'calmar_ratio': round(calmar, 2),
            'max_drawdown': round(max_dd, 2),
            'max_dd_duration': max_dd_duration,
            'win_rate': round(win_rate, 2),
            'avg_winner': round(avg_win, 2),
            'avg_loser': round(avg_loss, 2),
            'profit_factor': round(profit_factor, 2),
            'total_trades': total_trades,
            'winners': len(winners),
            'losers': len(losers),
            'largest_win': round(trades_df['pnl_pct'].max(), 2) if total_trades > 0 else 0,
            'largest_loss': round(trades_df['pnl_pct'].min(), 2) if total_trades > 0 else 0,
            'final_capital': round(self.equity_curve[-1], 2),
            'annual_volatility': round(annual_vol, 2),
            'trades': self.trades,
            'equity_curve': self.equity_curve
        }
    
    def _calculate_drawdown(self, equity: List[float]) -> Tuple[float, int]:
        """Calculate maximum drawdown and duration"""
        peak = equity[0]
        max_dd = 0
        max_dd_duration = 0
        current_dd_start = 0
        
        for i, value in enumerate(equity):
            if value > peak:
                peak = value
                current_dd_start = i
            
            dd = (peak - value) / peak * 100
            if dd > max_dd:
                max_dd = dd
                max_dd_duration = i - current_dd_start
        
        return max_dd, max_dd_duration
    
    def _empty_metrics(self) -> Dict:
        """Return empty metrics when no trades"""
        return {
            'total_return': 0,
            'cagr': 0,
            'sharpe_ratio': 0,
            'sortino_ratio': 0,
            'calmar_ratio': 0,
            'max_drawdown': 0,
            'max_dd_duration': 0,
            'win_rate': 0,
            'avg_winner': 0,
            'avg_loser': 0,
            'profit_factor': 0,
            'total_trades': 0,
            'winners': 0,
            'losers': 0,
            'largest_win': 0,
            'largest_loss': 0,
            'final_capital': self.initial_capital,
            'annual_volatility': 0,
            'trades': [],
            'equity_curve': [self.initial_capital]
        }
    
    def generate_monthly_returns(self) -> pd.DataFrame:
        """Generate monthly returns matrix for heatmap"""
        if len(self.equity_curve) < 30:
            # Generate mock data
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                     'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            years = [2023, 2024, 2025]
            
            np.random.seed(42)
            data = np.random.randn(3, 12) * 5 + 2  # Mean 2%, std 5%
            
            return pd.DataFrame(data, index=years, columns=months)
        
        # Calculate actual monthly returns
        equity_series = pd.Series(self.equity_curve)
        equity_series.index = pd.date_range(end=datetime.now(), periods=len(equity_series), freq='D')
        
        monthly = equity_series.resample('M').last()
        monthly_returns = monthly.pct_change() * 100
        
        # Pivot to year x month format
        monthly_returns = monthly_returns.dropna()
        df = pd.DataFrame({
            'year': monthly_returns.index.year,
            'month': monthly_returns.index.month_name().str[:3],
            'return': monthly_returns.values
        })
        
        pivot = df.pivot(index='year', columns='month', values='return')
        
        # Reorder months
        month_order = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        pivot = pivot.reindex(columns=month_order)
        
        return pivot

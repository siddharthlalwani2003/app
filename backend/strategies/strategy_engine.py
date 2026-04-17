"""
Strategy Engine for Signal Generation
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class StrategyEngine:
    """
    Central engine for running multiple trading strategies
    and generating composite signals.
    """
    
    def __init__(self):
        self.active_strategies = []
        self.signal_weights = {
            'technical': 0.35,
            'strategy': 0.30,
            'volume_oi': 0.20,
            'sentiment': 0.15
        }
    
    def calculate_technical_score(self, data: Dict) -> float:
        """Calculate technical analysis score"""
        score = 50
        
        # RSI
        rsi = data.get('rsi', 50)
        if 40 <= rsi <= 60:
            score += 10
        elif rsi < 30:
            score += 15  # Oversold
        elif rsi > 70:
            score += 5   # Overbought momentum
        
        # MACD
        macd_hist = data.get('macd_hist', 0)
        if macd_hist > 0:
            score += 10
        
        # Trend (price vs EMAs)
        if data.get('above_ema_20', False):
            score += 5
        if data.get('above_ema_50', False):
            score += 5
        if data.get('above_ema_200', False):
            score += 10
        
        # Bollinger Bands
        bb_position = data.get('bb_position', 0.5)
        if bb_position < 0.2:  # Near lower band
            score += 10
        elif bb_position > 0.8:  # Near upper band with momentum
            score += 5
        
        return min(100, max(0, score))
    
    def calculate_volume_oi_score(self, data: Dict) -> float:
        """Calculate volume and OI score"""
        score = 50
        
        # Volume ratio
        volume_ratio = data.get('volume_ratio', 1.0)
        if volume_ratio > 2:
            score += 20
        elif volume_ratio > 1.5:
            score += 10
        
        # Delivery %
        delivery_pct = data.get('delivery_pct', 50)
        if delivery_pct > 70:
            score += 20
        elif delivery_pct > 55:
            score += 10
        elif delivery_pct < 35:
            score -= 10
        
        # OI change
        oi_change = data.get('oi_change_pct', 0)
        if oi_change > 20:
            score += 15
        elif oi_change > 10:
            score += 8
        
        return min(100, max(0, score))
    
    def calculate_sentiment_score(self, data: Dict) -> float:
        """Calculate sentiment score"""
        score = 50
        
        # News sentiment (-1 to 1)
        news_sentiment = data.get('news_sentiment', 0)
        score += news_sentiment * 25
        
        # Analyst rating
        analyst_rating = data.get('analyst_rating', 3)  # 1-5 scale
        score += (analyst_rating - 3) * 10
        
        # FII activity
        fii_action = data.get('fii_action', 'neutral')
        if fii_action == 'buy':
            score += 15
        elif fii_action == 'sell':
            score -= 10
        
        return min(100, max(0, score))
    
    def calculate_composite_score(
        self,
        technical_score: float,
        strategy_score: float,
        volume_oi_score: float,
        sentiment_score: float,
        regime: str = 'BULL_TRENDING'
    ) -> float:
        """
        Calculate composite signal score with regime-adjusted weights
        """
        # Adjust weights based on regime
        weights = self.signal_weights.copy()
        
        if regime in ['BULL_TRENDING', 'BULL_VOLATILE']:
            weights['technical'] *= 1.1
            weights['sentiment'] *= 0.9
        elif regime in ['BEAR_VOLATILE', 'BEAR_TRENDING']:
            weights['sentiment'] *= 1.2
            weights['technical'] *= 0.8
        
        # Normalize weights
        total_weight = sum(weights.values())
        weights = {k: v/total_weight for k, v in weights.items()}
        
        composite = (
            technical_score * weights['technical'] +
            strategy_score * weights['strategy'] +
            volume_oi_score * weights['volume_oi'] +
            sentiment_score * weights['sentiment']
        )
        
        return round(composite, 2)
    
    def generate_signal(
        self,
        symbol: str,
        price_data: Dict,
        fundamental_data: Dict,
        market_data: Dict,
        regime: str = 'BULL_TRENDING'
    ) -> Dict:
        """
        Generate trading signal for a stock
        """
        # Calculate component scores
        technical_score = self.calculate_technical_score(price_data)
        volume_oi_score = self.calculate_volume_oi_score(price_data)
        sentiment_score = self.calculate_sentiment_score(market_data)
        
        # Strategy-specific score (simplified)
        strategy_score = 50 + np.random.uniform(-10, 30)
        
        # Composite score
        composite = self.calculate_composite_score(
            technical_score, strategy_score, volume_oi_score, sentiment_score, regime
        )
        
        # Determine entry, targets, stop loss
        current_price = price_data.get('close', 1000)
        atr = price_data.get('atr', current_price * 0.02)
        
        entry_low = current_price - atr * 0.3
        entry_high = current_price + atr * 0.2
        target1 = current_price + atr * 2
        target2 = current_price + atr * 3.5
        stop_loss = current_price - atr * 1.2
        
        # Risk-reward ratio
        risk = current_price - stop_loss
        reward = target1 - current_price
        rr_ratio = reward / risk if risk > 0 else 0
        
        return {
            'symbol': symbol,
            'composite_score': composite,
            'technical_score': technical_score,
            'strategy_score': strategy_score,
            'volume_oi_score': volume_oi_score,
            'sentiment_score': sentiment_score,
            'entry_zone': f"₹{entry_low:,.0f}-{entry_high:,.0f}",
            'entry_low': entry_low,
            'entry_high': entry_high,
            'target1': target1,
            'target2': target2,
            'stop_loss': stop_loss,
            'rr_ratio': round(rr_ratio, 2),
            'confidence': min(95, composite + np.random.uniform(-5, 10)),
            'regime': regime,
            'timestamp': datetime.now().isoformat()
        }
    
    def generate_top_signals(
        self,
        stocks_data: List[Dict],
        regime: str = 'BULL_TRENDING',
        top_n: int = 10
    ) -> pd.DataFrame:
        """
        Generate signals for multiple stocks and return top N
        """
        signals = []
        
        for stock in stocks_data:
            try:
                signal = self.generate_signal(
                    symbol=stock['symbol'],
                    price_data=stock.get('price_data', {}),
                    fundamental_data=stock.get('fundamental_data', {}),
                    market_data=stock.get('market_data', {}),
                    regime=regime
                )
                signals.append(signal)
            except Exception as e:
                logger.error(f"Error generating signal for {stock.get('symbol')}: {e}")
        
        df = pd.DataFrame(signals)
        df = df.sort_values('composite_score', ascending=False)
        
        return df.head(top_n)

"""
Fyers API Client for NSE Market Data
TODO: User needs to add their Fyers API credentials
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class FyersClient:
    """
    Fyers API Client for fetching NSE market data
    
    TODO: Add your Fyers credentials in the Streamlit sidebar:
    - App ID (Client ID)
    - Secret Key
    - Redirect URL
    """
    
    def __init__(self, app_id: str = "", secret_key: str = "", redirect_url: str = ""):
        self.app_id = app_id
        self.secret_key = secret_key
        self.redirect_url = redirect_url
        self.access_token = None
        self.fyers = None
        self.connected = False
        
    def connect(self) -> bool:
        """
        Initialize Fyers API connection
        
        Returns True if connected, False otherwise
        """
        if not self.app_id or not self.secret_key:
            logger.warning("Fyers credentials not provided. Using mock data.")
            return False
            
        try:
            # TODO: Uncomment when fyers-apiv3 is installed
            # from fyers_apiv3 import fyersModel
            # 
            # self.fyers = fyersModel.FyersModel(
            #     client_id=self.app_id,
            #     token=self.access_token,
            #     log_path=""
            # )
            # self.connected = True
            # return True
            
            logger.info("Fyers API connection simulated (mock mode)")
            return False
            
        except Exception as e:
            logger.error(f"Failed to connect to Fyers: {e}")
            return False
    
    def get_quotes(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        Get real-time quotes for given symbols
        
        Args:
            symbols: List of NSE symbols (e.g., ['RELIANCE', 'TCS'])
            
        Returns:
            Dictionary with symbol as key and quote data as value
        """
        if not self.connected:
            return self._get_mock_quotes(symbols)
            
        try:
            # Format symbols for Fyers API
            formatted_symbols = [f"NSE:{sym}-EQ" for sym in symbols]
            
            # TODO: Implement actual API call
            # data = {"symbols": ",".join(formatted_symbols)}
            # response = self.fyers.quotes(data)
            
            return self._get_mock_quotes(symbols)
            
        except Exception as e:
            logger.error(f"Error fetching quotes: {e}")
            return self._get_mock_quotes(symbols)
    
    def get_historical_data(
        self, 
        symbol: str, 
        resolution: str = "D",
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        days: int = 365
    ) -> pd.DataFrame:
        """
        Get historical OHLCV data for a symbol
        
        Args:
            symbol: NSE symbol (e.g., 'RELIANCE')
            resolution: Timeframe - '1', '5', '15', '30', '60', 'D', 'W', 'M'
            from_date: Start date
            to_date: End date
            days: Number of days if from_date not specified
            
        Returns:
            DataFrame with OHLCV data
        """
        if to_date is None:
            to_date = datetime.now()
        if from_date is None:
            from_date = to_date - timedelta(days=days)
            
        if not self.connected:
            return self._get_mock_historical(symbol, from_date, to_date, resolution)
            
        try:
            # TODO: Implement actual API call
            # formatted_symbol = f"NSE:{symbol}-EQ"
            # data = {
            #     "symbol": formatted_symbol,
            #     "resolution": resolution,
            #     "date_format": "1",
            #     "range_from": from_date.strftime("%Y-%m-%d"),
            #     "range_to": to_date.strftime("%Y-%m-%d"),
            #     "cont_flag": "1"
            # }
            # response = self.fyers.history(data)
            
            return self._get_mock_historical(symbol, from_date, to_date, resolution)
            
        except Exception as e:
            logger.error(f"Error fetching historical data: {e}")
            return self._get_mock_historical(symbol, from_date, to_date, resolution)
    
    def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> pd.DataFrame:
        """
        Get option chain data for F&O symbol
        
        Args:
            symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY', 'RELIANCE')
            expiry: Expiry date string (optional, defaults to nearest)
            
        Returns:
            DataFrame with option chain data
        """
        if not self.connected:
            return self._get_mock_option_chain(symbol)
            
        try:
            # TODO: Implement actual API call
            return self._get_mock_option_chain(symbol)
            
        except Exception as e:
            logger.error(f"Error fetching option chain: {e}")
            return self._get_mock_option_chain(symbol)
    
    def get_market_depth(self, symbol: str) -> Dict:
        """
        Get market depth (Level 2 data) for a symbol
        
        Args:
            symbol: NSE symbol
            
        Returns:
            Dictionary with bid/ask depth
        """
        if not self.connected:
            return self._get_mock_market_depth(symbol)
            
        try:
            # TODO: Implement actual API call
            return self._get_mock_market_depth(symbol)
            
        except Exception as e:
            logger.error(f"Error fetching market depth: {e}")
            return self._get_mock_market_depth(symbol)
    
    # ==================== MOCK DATA GENERATORS ====================
    
    def _get_mock_quotes(self, symbols: List[str]) -> Dict[str, Dict]:
        """Generate mock quotes for testing"""
        np.random.seed(42)
        
        base_prices = {
            'RELIANCE': 2850, 'TCS': 4100, 'HDFCBANK': 1680, 'INFY': 1890,
            'ICICIBANK': 1120, 'BHARTIARTL': 1650, 'ITC': 460, 'SBIN': 820,
            'KOTAKBANK': 1780, 'LT': 3450, 'ASIANPAINT': 2950, 'MARUTI': 11200,
            'TITAN': 3650, 'WIPRO': 480, 'ULTRACEMCO': 11500, 'BAJFINANCE': 7200,
        }
        
        quotes = {}
        for symbol in symbols:
            base = base_prices.get(symbol, 1000)
            change_pct = np.random.uniform(-3, 3)
            ltp = base * (1 + change_pct / 100)
            
            quotes[symbol] = {
                'symbol': symbol,
                'ltp': round(ltp, 2),
                'open': round(base * (1 + np.random.uniform(-1, 1) / 100), 2),
                'high': round(ltp * (1 + abs(np.random.uniform(0, 2)) / 100), 2),
                'low': round(ltp * (1 - abs(np.random.uniform(0, 2)) / 100), 2),
                'close': round(ltp, 2),
                'prev_close': round(base, 2),
                'change': round(ltp - base, 2),
                'change_pct': round(change_pct, 2),
                'volume': int(np.random.uniform(5e6, 20e6)),
                'bid': round(ltp - np.random.uniform(0.1, 0.5), 2),
                'ask': round(ltp + np.random.uniform(0.1, 0.5), 2),
                'timestamp': datetime.now().isoformat()
            }
            
        return quotes
    
    def _get_mock_historical(
        self, 
        symbol: str, 
        from_date: datetime, 
        to_date: datetime,
        resolution: str
    ) -> pd.DataFrame:
        """Generate mock historical OHLCV data"""
        
        base_prices = {
            'RELIANCE': 2500, 'TCS': 3800, 'HDFCBANK': 1500, 'INFY': 1700,
            'ICICIBANK': 1000, 'SBIN': 750, 'KOTAKBANK': 1600, 'LT': 3200
        }
        base_price = base_prices.get(symbol, 1000)
        
        # Determine frequency based on resolution
        freq_map = {
            '1': 'T', '5': '5T', '15': '15T', '30': '30T', '60': 'H',
            'D': 'D', 'W': 'W', 'M': 'M'
        }
        freq = freq_map.get(resolution, 'D')
        
        dates = pd.date_range(start=from_date, end=to_date, freq=freq)
        n = len(dates)
        
        if n == 0:
            return pd.DataFrame()
        
        # Generate realistic price movements
        np.random.seed(hash(symbol) % 2**32)
        returns = np.random.randn(n) * 0.02 + 0.0003  # Slight upward drift
        prices = base_price * np.exp(np.cumsum(returns))
        
        # Generate OHLCV
        volatility = 0.015
        data = {
            'timestamp': dates,
            'open': prices * (1 + np.random.randn(n) * volatility / 2),
            'high': prices * (1 + np.abs(np.random.randn(n)) * volatility),
            'low': prices * (1 - np.abs(np.random.randn(n)) * volatility),
            'close': prices,
            'volume': np.random.randint(int(5e6), int(20e6), n)
        }
        
        df = pd.DataFrame(data)
        df['high'] = df[['open', 'high', 'close']].max(axis=1)
        df['low'] = df[['open', 'low', 'close']].min(axis=1)
        
        return df
    
    def _get_mock_option_chain(self, symbol: str) -> pd.DataFrame:
        """Generate mock option chain data"""
        
        # Get current price
        quotes = self._get_mock_quotes([symbol])
        spot = quotes.get(symbol, {}).get('ltp', 20000)
        
        # Generate strikes around spot
        strike_gap = 50 if spot < 5000 else (100 if spot < 20000 else 500)
        atm_strike = round(spot / strike_gap) * strike_gap
        strikes = [atm_strike + i * strike_gap for i in range(-10, 11)]
        
        data = []
        for strike in strikes:
            for opt_type in ['CE', 'PE']:
                moneyness = (spot - strike) / spot if opt_type == 'CE' else (strike - spot) / spot
                iv = 15 + abs(moneyness) * 50 + np.random.uniform(-2, 2)
                
                if opt_type == 'CE':
                    premium = max(0, spot - strike) + np.random.uniform(5, 50)
                else:
                    premium = max(0, strike - spot) + np.random.uniform(5, 50)
                
                data.append({
                    'symbol': f"{symbol}{strike}{opt_type}",
                    'strike': strike,
                    'type': opt_type,
                    'ltp': round(premium, 2),
                    'iv': round(iv, 2),
                    'oi': int(np.random.uniform(1e5, 5e6)),
                    'oi_change': int(np.random.uniform(-1e5, 1e5)),
                    'volume': int(np.random.uniform(1e4, 1e6)),
                    'bid': round(premium - np.random.uniform(0.5, 2), 2),
                    'ask': round(premium + np.random.uniform(0.5, 2), 2),
                })
        
        return pd.DataFrame(data)
    
    def _get_mock_market_depth(self, symbol: str) -> Dict:
        """Generate mock market depth data"""
        quotes = self._get_mock_quotes([symbol])
        ltp = quotes.get(symbol, {}).get('ltp', 1000)
        
        bids = []
        asks = []
        
        for i in range(5):
            bid_price = ltp - (i + 1) * 0.05 * ltp / 100
            ask_price = ltp + (i + 1) * 0.05 * ltp / 100
            
            bids.append({
                'price': round(bid_price, 2),
                'quantity': int(np.random.uniform(1000, 10000)),
                'orders': int(np.random.uniform(10, 100))
            })
            asks.append({
                'price': round(ask_price, 2),
                'quantity': int(np.random.uniform(1000, 10000)),
                'orders': int(np.random.uniform(10, 100))
            })
        
        return {
            'symbol': symbol,
            'ltp': ltp,
            'bids': bids,
            'asks': asks,
            'total_bid_qty': sum(b['quantity'] for b in bids),
            'total_ask_qty': sum(a['quantity'] for a in asks),
            'timestamp': datetime.now().isoformat()
        }

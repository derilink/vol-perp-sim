"""
Data fetcher module using CCXT to get market data for Vol-Perp simulation.
"""
import ccxt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional


def fetch_ohlcv_data(
    symbol: str = "ETH/USDT",
    exchange_name: str = "binance",
    timeframe: str = "1m",
    days: int = 7,
    limit: Optional[int] = None
) -> pd.DataFrame:
    """
    Fetch OHLCV data using CCXT.
    
    Args:
        symbol: Trading pair (e.g., "ETH/USDT")
        exchange_name: Exchange name (e.g., "binance", "coinbase")
        timeframe: Candle timeframe (e.g., "1m", "5m", "1h")
        days: Number of days of historical data
        limit: Maximum number of candles (if None, calculated from days)
    
    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume
    """
    try:
        exchange_class = getattr(ccxt, exchange_name)
        exchange = exchange_class({
            'enableRateLimit': True,
        })
    except AttributeError:
        raise ValueError(f"Exchange '{exchange_name}' not found in CCXT")
    
    # Calculate timeframe in seconds
    timeframe_map = {
        '1m': 60,
        '5m': 300,
        '15m': 900,
        '1h': 3600,
        '4h': 14400,
        '1d': 86400,
    }
    
    if timeframe not in timeframe_map:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    
    timeframe_seconds = timeframe_map[timeframe]
    
    # Calculate limit if not provided
    if limit is None:
        total_seconds = days * 24 * 3600
        limit = int(total_seconds / timeframe_seconds)
    
    # Fetch data
    print(f"Fetching {limit} candles of {symbol} from {exchange_name}...")
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    
    # Convert to DataFrame
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    
    print(f"Fetched {len(df)} candles from {df.index[0]} to {df.index[-1]}")
    return df


def calculate_rolling_volatility(
    df: pd.DataFrame,
    window: int = 60,
    annualize: bool = True
) -> pd.Series:
    """
    Calculate rolling realized volatility from price data.
    
    Args:
        df: DataFrame with 'close' column
        window: Number of periods for rolling window
        annualize: Whether to annualize the volatility
    
    Returns:
        Series of rolling volatility values
    """
    # Calculate returns
    returns = df['close'].pct_change()
    
    # Rolling standard deviation
    rolling_std = returns.rolling(window=window).std()
    
    if annualize:
        # Annualize based on timeframe
        # Assuming 1-minute data: 525600 minutes per year
        periods_per_year = 525600
        if len(df) > 0:
            # Estimate timeframe from data frequency
            freq_minutes = (df.index[1] - df.index[0]).total_seconds() / 60
            periods_per_year = int(525600 / freq_minutes)
        
        rolling_vol = rolling_std * np.sqrt(periods_per_year)
    else:
        rolling_vol = rolling_std
    
    return rolling_vol


def prepare_simulation_data(
    symbol: str = "ETH/USDT",
    exchange_name: str = "coinbase",
    timeframe: str = "1m",
    days: int = 7,
    vol_window: int = 60
) -> pd.DataFrame:
    """
    Fetch and prepare data for simulation.
    
    Returns DataFrame with:
    - timestamp (index)
    - spot (close price)
    - volatility (rolling implied vol estimate)
    """
    # Fetch OHLCV
    df = fetch_ohlcv_data(symbol, exchange_name, timeframe, days)
    
    # Calculate rolling volatility
    df['volatility'] = calculate_rolling_volatility(df, window=vol_window)
    
    # Rename close to spot for clarity
    df.rename(columns={'close': 'spot'}, inplace=True)
    
    # Forward fill volatility (use last known value)
    df['volatility'] = df['volatility'].ffill()
    df['volatility'] = df['volatility'].fillna(0.5)  # Default to 50% if no data
    
    # Select only needed columns
    result = df[['spot', 'volatility']].copy()
    
    return result


if __name__ == "__main__":
    # Test data fetching
    print("Testing data fetcher...")
    df = prepare_simulation_data(symbol="ETH/USDT", days=1, timeframe="1m")
    print("\nFirst few rows:")
    print(df.head(10))
    print("\nLast few rows:")
    print(df.tail(10))
    print(f"\nData shape: {df.shape}")
    print(f"Volatility range: {df['volatility'].min():.2%} - {df['volatility'].max():.2%}")


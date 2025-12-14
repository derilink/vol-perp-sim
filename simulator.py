"""
Time-series simulation engine for Vol-Perp market.
"""
import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from sim import VolPerpMarket, VolPerpMarketConfig, MarketState
import time


# 10 minutes in seconds
TEN_MINUTES = 10 * 60


def create_eth_market_config(
    c: float = 1e-6,
    lambda_risk_premium: float = 0.1,
    f_max: float = 1.0  # Cap funding per 10-min interval
) -> VolPerpMarketConfig:
    """
    Create market config for ETH Vol-Perp with 10-minute intervals.
    """
    return VolPerpMarketConfig(
        symbol="ETH-USD",
        c=c,
        funding_interval_seconds=TEN_MINUTES,
        reset_interval_seconds=TEN_MINUTES,  # Strike resets every 10 mins
        f_max=f_max,
        lambda_risk_premium=lambda_risk_premium,
        spread_min=0.0,
        spread_max=0.0,
        maintenance_margin_ratio_short=0.3,
        initial_margin_ratio_short=0.5,
        maintenance_margin_ratio_long=0.05,
        initial_margin_ratio_long=0.1,
    )


def simulate_market_over_time(
    price_data: pd.DataFrame,
    config: Optional[VolPerpMarketConfig] = None,
    initial_strike: Optional[float] = None,
    position_entry_time: Optional[pd.Timestamp] = None,
    position_size: float = 1.0,
    position_is_long: bool = True
) -> pd.DataFrame:
    """
    Simulate Vol-Perp market evolution over time series.
    
    Args:
        price_data: DataFrame with 'spot' and 'volatility' columns, indexed by timestamp
        config: Market configuration (uses default ETH config if None)
        initial_strike: Initial strike price (uses first spot if None)
        position_entry_time: When to enter position (None = no position)
        position_size: Position size (positive for long, negative for short)
        position_is_long: Whether position is long (if True, size should be positive)
    
    Returns:
        DataFrame with simulation results:
        - timestamp (index)
        - spot, strike, mark_price, intrinsic_price, variance_term, phi
        - funding_rate, cumulative_funding_index
        - position_unrealized_pnl, position_funding_pnl, position_total_pnl
    """
    if config is None:
        config = create_eth_market_config()
    
    if initial_strike is None:
        initial_strike = price_data['spot'].iloc[0]
    
    # Initialize market
    initial_spot = price_data['spot'].iloc[0]
    initial_vol = price_data['volatility'].iloc[0]
    initial_timestamp = price_data.index[0]
    initial_ts = int(initial_timestamp.timestamp())
    
    market = VolPerpMarket.compute_mark_price(
        config=config,
        spot=initial_spot,
        strike=initial_strike,
        sigma_annual=initial_vol,
        liquidity_spread=0.0,
    )
    
    vol_perp_market = VolPerpMarket(config=config, state=market)
    
    # Fix timestamps to use simulation start time, not current time
    vol_perp_market.state.strike.last_reset_ts = initial_ts
    vol_perp_market.state.funding.last_funding_ts = initial_ts
    vol_perp_market.state.last_oracle_update_ts = initial_ts
    
    # Track position
    position_entry_mark = None
    position_entry_index = None
    position_entry_funding_index = None
    
    # Results storage
    results = []
    
    # Convert timestamps to unix for market operations
    timestamps = price_data.index
    spots = price_data['spot'].values
    volatilities = price_data['volatility'].values
    
    for i, (ts, spot, vol) in enumerate(zip(timestamps, spots, volatilities)):
        # Check if we should enter position
        if position_entry_time is not None and position_entry_index is None:
            if ts >= position_entry_time:
                # Enter position
                actual_size = position_size if position_is_long else -abs(position_size)
                position_entry_mark = vol_perp_market.state.mark_price
                position_entry_funding_index = vol_perp_market.state.funding.global_funding_index
                position_entry_index = i
                # Create position in market
                from sim import Position
                vol_perp_market.positions['sim_trader'] = Position(
                    size=actual_size,
                    margin_balance=10000.0,  # Dummy margin for simulation
                    funding_index=vol_perp_market.state.funding.global_funding_index,
                    strike_epoch=vol_perp_market.state.strike.epoch
                )
        
        # Update spot price
        vol_perp_market.state.spot = spot
        
        # Check for strike reset (every 10 minutes)
        now_ts = int(ts.timestamp())
        if vol_perp_market.can_reset_strike(now_ts):
            # Reset strike to current spot (simplified - in reality would use TWAP)
            new_strike = spot
            vol_perp_market.reset_strike(new_strike, now_ts)
            # Realize strike P&L for position if exists
            if 'sim_trader' in vol_perp_market.positions:
                vol_perp_market.realize_strike_pnl('sim_trader', spot)
        
        # Recalculate mark price with new spot and volatility
        new_state = VolPerpMarket.compute_mark_price(
            config=config,
            spot=spot,
            strike=vol_perp_market.state.strike.current_strike,
            sigma_annual=vol,
            liquidity_spread=0.0,
        )
        
        # Update market state (preserve funding and strike state)
        vol_perp_market.state.mark_price = new_state.mark_price
        vol_perp_market.state.intrinsic_price = new_state.intrinsic_price
        vol_perp_market.state.variance_term = new_state.variance_term
        vol_perp_market.state.phi = new_state.phi
        vol_perp_market.state.last_oracle_update_ts = now_ts
        
        # Update funding
        vol_perp_market.update_funding(now_ts)
        
        # Settle funding for position if exists
        if 'sim_trader' in vol_perp_market.positions:
            vol_perp_market.settle_funding('sim_trader')
        
        # Calculate position PnL
        position_unrealized_pnl = 0.0
        position_funding_pnl = 0.0
        position_total_pnl = 0.0
        
        if position_entry_index is not None and i >= position_entry_index:
            pos = vol_perp_market.positions.get('sim_trader')
            if pos:
                # Unrealized PnL from mark price change
                mark_change = vol_perp_market.state.mark_price - position_entry_mark
                position_unrealized_pnl = mark_change * pos.size
                
                # Funding PnL: difference in funding index since entry
                funding_index_change = vol_perp_market.state.funding.global_funding_index - position_entry_funding_index
                position_funding_pnl = funding_index_change * pos.size
                
                # Total PnL
                position_total_pnl = position_unrealized_pnl + position_funding_pnl
        
        # Calculate funding rate (time value per contract)
        funding_rate = vol_perp_market.state.mark_price - vol_perp_market.state.intrinsic_price
        
        # Store results
        results.append({
            'timestamp': ts,
            'spot': spot,
            'strike': vol_perp_market.state.strike.current_strike,
            'mark_price': vol_perp_market.state.mark_price,
            'intrinsic_price': vol_perp_market.state.intrinsic_price,
            'variance_term': vol_perp_market.state.variance_term,
            'phi': vol_perp_market.state.phi,
            'volatility': vol,
            'funding_rate': funding_rate,
            'cumulative_funding_index': vol_perp_market.state.funding.global_funding_index,
            'position_unrealized_pnl': position_unrealized_pnl,
            'position_funding_pnl': position_funding_pnl,
            'position_total_pnl': position_total_pnl,
            'strike_epoch': vol_perp_market.state.strike.epoch,
        })
    
    # Convert to DataFrame
    df_results = pd.DataFrame(results)
    df_results.set_index('timestamp', inplace=True)
    
    return df_results


if __name__ == "__main__":
    # Test simulation
    from data_fetcher import prepare_simulation_data
    
    print("Testing simulation engine...")
    print("Fetching ETH data...")
    price_data = prepare_simulation_data(symbol="ETH/USDT", days=1, timeframe="1m")
    
    print("\nRunning simulation...")
    results = simulate_market_over_time(
        price_data=price_data,
        position_entry_time=price_data.index[100],  # Enter after 100 minutes
        position_size=1.0,
        position_is_long=True
    )
    
    print("\nSimulation results:")
    print(results.head(10))
    print(f"\nTotal timesteps: {len(results)}")
    print(f"Final mark price: {results['mark_price'].iloc[-1]:.4f}")
    print(f"Final total PnL: {results['position_total_pnl'].iloc[-1]:.4f}")


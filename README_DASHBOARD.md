# Vol-Perp Interactive Dashboard

Interactive proof-of-concept dashboard for simulating Volatility Perpetual (Vol-Perp) markets.

## Features

- **Real-time Market Data**: Fetches ETH/USD price data using CCXT (Coinbase)
- **10-Minute Intervals**: Strike resets and funding payments every 10 minutes
- **Interactive Simulation**: Adjust parameters and see results in real-time
- **Comprehensive Charts**:
  - Price evolution (Spot, Strike, Mark)
  - Mark price components breakdown
  - Position PnL tracking
  - Funding rate visualization

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Start the Dashboard

```bash
python dashboard.py
```

Then open your browser to: `http://127.0.0.1:8050`

### Dashboard Controls

1. **Days of Data**: Select 1-7 days of historical data
2. **Contract Scaling (c)**: Adjust the contract scaling parameter
3. **Risk Premium (λ)**: Set the risk premium multiplier
4. **Position Entry Time**: Choose when to enter position (0-100% of timeline)
5. **Position Size**: Set position size
6. **Position Type**: Long or Short

### Understanding the Charts

1. **Price Chart**: Shows spot price, strike (resets every 10 min), and mark price
2. **Mark Components**: Breakdown of mark price into intrinsic, variance term, and risk premium
3. **PnL Chart**: Unrealized PnL, funding PnL, and total PnL over time
4. **Funding Chart**: Funding rate per 10-minute interval and cumulative funding index

## Key Parameters

- **Strike Reset**: Every 10 minutes (600 seconds)
- **Funding Interval**: Every 10 minutes (600 seconds)
- **Default Symbol**: ETH/USD
- **Default Exchange**: Coinbase (fallback if Binance unavailable)

## Notes

- Coinbase API limits 1-minute candles to ~300 candles (about 5 hours)
- For longer simulations, use longer timeframes (e.g., "5m" or "15m")
- The simulation uses rolling volatility calculated from price history
- Strike resets use current spot price (simplified - production would use TWAP)

## Files

- `dashboard.py`: Main dashboard application
- `data_fetcher.py`: CCXT integration for market data
- `simulator.py`: Time-series simulation engine
- `sim.py`: Core Vol-Perp market implementation


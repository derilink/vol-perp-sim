# AGENTS.md - Instructions for AI Agents

This document provides instructions for AI agents to launch and manage the three dashboards in this Vol-Perp project.

## Project Overview

This project contains three interactive Plotly Dash dashboards:

1. **Vol-Perp Dashboard** (Port 8050): Volatility Perpetual market simulation
2. **Index Dashboard** (Port 8051): Index visualization with daily strike resets
3. **EMA Index Dashboard** (Port 8052): EMA-based index calculations

## Prerequisites

### 1. Install Dependencies

First, ensure all required Python packages are installed:

```bash
pip install -r requirements.txt
```

Or if using pip3:

```bash
pip3 install -r requirements.txt
```

### 2. Verify Python Version

The project requires Python 3.8 or higher. Verify with:

```bash
python3 --version
```

## Dashboard Files

The three dashboard files are:

- `dashboard.py` - Vol-Perp Dashboard (port 8050)
- `index_dashboard.py` - Index Dashboard (port 8051)
- `ema_index_dashboard.py` - EMA Index Dashboard (port 8052)

## Launch Instructions

### Option 1: Launch All Dashboards Simultaneously (Recommended)

Run all three dashboards in the background:

```bash
cd /path/to/vol-perp
python3 dashboard.py &
python3 index_dashboard.py &
python3 ema_index_dashboard.py &
```

Or using nohup to keep them running after terminal closes:

```bash
cd /path/to/vol-perp
nohup python3 dashboard.py > dashboard.log 2>&1 &
nohup python3 index_dashboard.py > index_dashboard.log 2>&1 &
nohup python3 ema_index_dashboard.py > ema_dashboard.log 2>&1 &
```

### Option 2: Launch Dashboards Individually

**Vol-Perp Dashboard:**
```bash
cd /path/to/vol-perp
python3 dashboard.py
```
Access at: http://127.0.0.1:8050

**Index Dashboard:**
```bash
cd /path/to/vol-perp
python3 index_dashboard.py
```
Access at: http://127.0.0.1:8051

**EMA Index Dashboard:**
```bash
cd /path/to/vol-perp
python3 ema_index_dashboard.py
```
Access at: http://127.0.0.1:8052

## Verification Steps

After launching, verify all dashboards are running:

```bash
# Check if ports are in use
lsof -ti:8050 && echo "✓ Dashboard 1 running" || echo "✗ Dashboard 1 not running"
lsof -ti:8051 && echo "✓ Dashboard 2 running" || echo "✗ Dashboard 2 not running"
lsof -ti:8052 && echo "✓ Dashboard 3 running" || echo "✗ Dashboard 3 not running"
```

Or check all at once:

```bash
lsof -ti:8050,8051,8052 && echo "All dashboards running" || echo "Some dashboards not running"
```

## Stopping Dashboards

To stop all dashboards:

```bash
# Kill processes on specific ports
lsof -ti:8050 | xargs kill -9 2>/dev/null
lsof -ti:8051 | xargs kill -9 2>/dev/null
lsof -ti:8052 | xargs kill -9 2>/dev/null
```

Or stop all at once:

```bash
lsof -ti:8050,8051,8052 | xargs kill -9 2>/dev/null
```

## Troubleshooting

### Port Already in Use

If a port is already in use, either:
1. Stop the existing process on that port
2. Modify the port number in the dashboard file (change `port=8050` to another port)

### Missing Dependencies

If you see import errors, install missing packages:

```bash
pip3 install ccxt pandas numpy plotly dash dash-bootstrap-components
```

### Exchange API Issues

- **Binance**: May be blocked in some regions. Dashboards have fallback to Coinbase.
- **Coinbase**: Used as fallback if Binance fails.

### Data Loading Issues

- Ensure internet connection for fetching market data
- Check exchange API availability
- Some exchanges have rate limits - wait a few seconds between requests

## Dashboard Details

### 1. Vol-Perp Dashboard (dashboard.py)
- **Port**: 8050
- **Purpose**: Simulates Volatility Perpetual market
- **Features**: 
  - 10-minute strike resets
  - Funding rate calculations
  - Position PnL tracking
- **Data**: ETH/USD hourly data

### 2. Index Dashboard (index_dashboard.py)
- **Port**: 8051
- **Purpose**: Index visualization with formula y = c*(x-K)^p
- **Features**:
  - Daily strike resets (00:00 UTC)
  - Formula property visualization
  - Interactive parameter adjustment
- **Data**: ETH/USDT hourly data from Binance

### 3. EMA Index Dashboard (ema_index_dashboard.py)
- **Port**: 8052
- **Purpose**: EMA-based index calculations
- **Features**:
  - I(t) = c × [(x(t) - K(t)) / K(t)]²
  - I_log(t) = m × [ln(S(t)/K(t))]²
  - Exponential moving average calculations
- **Data**: ETH/USDT hourly data from Binance

## File Structure

```
vol-perp/
├── dashboard.py              # Vol-Perp Dashboard
├── index_dashboard.py        # Index Dashboard
├── ema_index_dashboard.py    # EMA Index Dashboard
├── sim.py                    # Core Vol-Perp market implementation
├── simulator.py              # Time-series simulation engine
├── data_fetcher.py           # CCXT data fetching module
├── requirements.txt          # Python dependencies
├── proposal.md               # Product proposal document
├── README_DASHBOARD.md       # Dashboard documentation
├── README_INDEX_DASHBOARD.md # Index dashboard specification
├── INDEX_EXPLANATION.md      # Index explanation
└── AGENTS.md                 # This file
```

## Quick Start for AI Agents

**Step-by-step launch sequence:**

1. **Navigate to project directory:**
   ```bash
   cd /path/to/vol-perp
   ```

2. **Install dependencies (if not already installed):**
   ```bash
   pip3 install -r requirements.txt
   ```

3. **Launch all dashboards:**
   ```bash
   python3 dashboard.py &
   python3 index_dashboard.py &
   python3 ema_index_dashboard.py &
   ```

4. **Wait 3-5 seconds for startup, then verify:**
   ```bash
   sleep 5
   lsof -ti:8050,8051,8052 && echo "All dashboards running successfully"
   ```

5. **Provide access URLs to user:**
   - http://127.0.0.1:8050 (Vol-Perp Dashboard)
   - http://127.0.0.1:8051 (Index Dashboard)
   - http://127.0.0.1:8052 (EMA Index Dashboard)

## Notes for AI Agents

- All dashboards run independently - they can be started/stopped separately
- Each dashboard uses a different port to avoid conflicts
- Dashboards fetch real-time market data using CCXT library
- First data load may take 10-30 seconds depending on network speed
- Dashboards are interactive - users can adjust parameters and see real-time updates
- If a dashboard fails to start, check the terminal output for error messages
- All dashboards use UTC timezone for consistency

## Support

If dashboards fail to launch:
1. Check Python version (requires 3.8+)
2. Verify all dependencies are installed
3. Check if ports 8050, 8051, 8052 are available
4. Review error messages in terminal output
5. Ensure internet connection for data fetching


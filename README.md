# Vol-Perp Project

A comprehensive suite of dashboards and simulations for Volatility Perpetual (Vol-Perp) markets and index calculations.

## Overview

This project contains three interactive dashboards:

1. **Vol-Perp Dashboard**: Simulates a Volatility Perpetual market with 10-minute strike resets
2. **Index Dashboard**: Visualizes index formulas with daily strike resets
3. **EMA Index Dashboard**: Calculates EMA-based indices with exponential moving averages

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Launch All Dashboards

```bash
python3 dashboard.py &
python3 index_dashboard.py &
python3 ema_index_dashboard.py &
```

Then access:
- Vol-Perp Dashboard: http://127.0.0.1:8050
- Index Dashboard: http://127.0.0.1:8051
- EMA Index Dashboard: http://127.0.0.1:8052

## Documentation

- **AGENTS.md**: Instructions for AI agents to launch dashboards
- **README_DASHBOARD.md**: Vol-Perp dashboard documentation
- **README_INDEX_DASHBOARD.md**: Index dashboard specification
- **INDEX_EXPLANATION.md**: Explanation of index mechanics
- **proposal.md**: Product proposal and design specification

## Project Structure

```
vol-perp/
├── dashboard.py              # Vol-Perp Dashboard (port 8050)
├── index_dashboard.py        # Index Dashboard (port 8051)
├── ema_index_dashboard.py    # EMA Index Dashboard (port 8052)
├── sim.py                    # Core Vol-Perp market implementation
├── simulator.py              # Time-series simulation engine
├── data_fetcher.py           # CCXT data fetching module
├── requirements.txt          # Python dependencies
└── [documentation files]
```

## Requirements

- Python 3.8+
- See `requirements.txt` for package dependencies

## Features

- Real-time market data via CCXT (Binance/Coinbase)
- Interactive Plotly Dash visualizations
- Multiple index calculation methods
- Configurable parameters
- Historical data analysis

## License

See individual files for licensing information.


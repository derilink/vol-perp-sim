# Index Dashboard Specification

## Index Formula

**General case (p ≠ 1):**
\[
I_t = c \cdot (S_t - K_t)^p
\]

**Special case (p = 1):**
\[
I_t = c \cdot |S_t - K_t|
\]

Where:
- \(I_t\) = index value at time \(t\)
- \(S_t\) = ETH spot price at time \(t\) (1-hour frequency)
- \(K_t\) = strike price for day \(d\) (where \(t \in \text{day } d\))
- \(c\) = scaling coefficient (user input, default = 1)
- \(p\) = power/exponent (user input)

## Strike Price (K) Calculation

For day \(d\):
\[
K_d = \frac{1}{N} \sum_{i=23:00}^{23:59} S_{d-1,i}
\]

Where:
- \(K_d\) = strike for day \(d\)
- \(S_{d-1,23:00}\) = spot price at 23:00 UTC hour on day \(d-1\) (for hourly data, this is the 23:00 candle)
- \(K_t = K_d\) for all \(t \in \text{day } d\) (constant throughout day \(d\))

## Data Requirements

- **Asset**: ETH spot price (ETH/USDT)
- **Exchange**: Binance
- **Frequency**: 1-hour candles
- **Duration**: 1 month of historical data
- **Day boundaries**: UTC days (00:00:00 to 23:59:59)

## Dashboard Features

1. **User Inputs:**
   - \(p\) (power/exponent) - text input
   - \(c\) (scaling coefficient) - text input, default = 1

2. **Display:**
   - **Formula Display**: Show the current formula based on \(p\) (with special case for \(p=1\))
     - Display format: "y = c*(x-K)^p" or "y = c*|x-K|"
     - Show current values of \(c\) and \(p\) in the formula
   - **Chart**: Single chart with:
     - Index time series: \(I_t\) vs time (left y-axis)
     - Spot price: \(S_t\) vs time (right y-axis)
     - Daily strike lines: horizontal lines for each day's \(K_d\) value (right y-axis)

3. **Error Handling:**
   - If \(S_t < K_t\) and \(p\) is not an integer, return an error (cannot compute \((S_t - K_t)^p\) for negative base with non-integer exponent)

4. **Visual Elements:**
   - Index time series: \(I_t\) vs time
   - Daily strike lines: horizontal lines for each day's \(K_d\) value
   - Spot price line: \(S_t\) vs time
   - Dual y-axes: Index on left, Spot/Strike on right

## Technical Details

- **Day boundaries**: UTC days (00:00:00 UTC to 23:59:59 UTC)
- **Strike calculation window**: 23:00 UTC hour on day \(d-1\) (for hourly data, this is the 23:00 candle)
- **Strike application**: Constant \(K_d\) throughout entire day \(d\)
- **Technology**: Plotly Dash for interactive dashboard
- **Data source**: CCXT (Coinbase or Binance) for ETH price data

## Implementation Notes

- Calculate daily strikes by averaging all 1-minute prices from 23:00-23:59 UTC on previous day
- For each day, draw a horizontal line at the strike level
- Handle edge cases:
  - First day: May not have previous day's 23:00-23:59 data (use first available data or skip)
  - Negative values with non-integer p: Show error message
  - p=1: Use absolute value formula


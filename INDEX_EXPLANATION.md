# Index Explanation: y = |x - K|

## Overview

The index formula **y = |x - K|** measures the absolute distance between the current spot price (x) and a reference strike price (K).

## How It Works

### Components

- **x**: Current spot price (e.g., ETH price)
- **K**: Strike price (reference point)
- **y**: Index value (output)

### Strike Reset Mechanism

- **K resets daily** at 00:00 UTC
- **K for day d** = Average price from 23:00-23:59 UTC on day d-1
- **K remains constant** throughout each day

### Index Behavior

The index value **y** represents how far the current price has moved from the strike:

- **When x = K**: y = 0 (price equals strike)
- **When x > K**: y = x - K (price above strike)
- **When x < K**: y = K - x (price below strike)

### Example

**Day 1:**
- K = 3000 (set from previous day's 23:00 average)
- If x = 3200 → y = |3200 - 3000| = 200
- If x = 2800 → y = |2800 - 3000| = 200

**Day 2 (after reset):**
- K = 3100 (new strike from Day 1's 23:00 average)
- If x = 3200 → y = |3200 - 3100| = 100

## Key Properties

1. **Symmetric**: Equal distance above or below K gives same index value
2. **Always non-negative**: y ≥ 0
3. **Measures volatility**: Higher index = larger price deviation from strike
4. **Daily reset**: Each day gets a fresh reference point (K)

## Scaling

With scaling coefficient **c**: **y = c × |x - K|**

- **c = 1**: Index equals absolute price deviation
- **c < 1**: Index scaled down (e.g., c = 0.0005)
- **c > 1**: Index scaled up

## Use Case

This index tracks **price movement magnitude** relative to a daily resetting strike, providing a measure of volatility or price dispersion from the reference point.


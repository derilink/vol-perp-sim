```markdown
# Product Proposal: The Volatility Perpetual

**Date:** December 10, 2025  
**Subject:** Proposal for a novel, delta-neutral perpetual derivative for trading single-asset volatility.

---

## Executive Summary

This document proposes the creation of a new class of derivative: the **Volatility Perpetual (Vol-Perp)**. This instrument is engineered to provide traders with pure, delta-neutral exposure to the at-the-money (ATM) realized volatility of a single underlying asset (e.g., BTC or ETH).

Unlike existing products that bundle volatility with directional bets, the Vol-Perp isolates Gamma, allowing market participants to speculate on or hedge against price movement magnitude, independent of direction.

The Vol-Perp uses a quadratic payoff function,

$$
P(S) = c \cdot (S - K)^2,
$$

combined with a floating strike \(K\) that resets daily to the current asset price. This design is fundamentally sound, hedgeable, and avoids the fatal flaws of simplistic "straddle-like" payoffs.

- The **long holder** profits from price movement and pays a funding rate analogous to an option's theta.
- The **short holder** collects this funding in exchange for taking on a constant, quantifiable Gamma risk.

This creates a clean, efficient, and liquid marketplace for at-the-money volatility.

---

## 1. Product Concept & Vision

The current crypto derivatives market lacks a capital-efficient instrument for trading pure, single-asset volatility. Traders seeking this exposure are forced to use complex, multi-leg options strategies (like straddles) or instruments like Squeeth (\(S^2\)) that are fundamentally directional and better suited for leveraged bullish bets.

The Vol-Perp is designed to fill this gap. Its vision is to be the benchmark instrument for trading at-the-money realized volatility for major digital assets, offering a liquid, perpetual, and easy-to-understand alternative to the options market.

---

## 2. Core Mechanics

The instrument's success relies on a set of carefully designed, synergistic mechanics.

### 2.1. The Payoff Function: \(P(S) = c \cdot (S - K)^2\)

The core of the product is its smooth, parabolic payoff. This is a deliberate choice over a \(y = |x - K|\) "V-shape" payoff, as it is continuously differentiable.

**Benefits:**

- **Hedgeable Delta:**  
  The Delta,
  \[
  \Delta = \frac{\partial P}{\partial S} = 2c(S - K),
  \]
  is smooth and predictable, allowing market makers to hedge perfectly. It is zero at the strike \(K\).

- **Constant Gamma:**  
  The Gamma,
  \[
  \Gamma = \frac{\partial^2 P}{\partial S^2} = 2c,
  \]
  is constant. This makes the instrument's core risk (volatility exposure) known, quantifiable, and hedgeable for market makers.

---

### 2.2. The Floating Strike (\(K\))

To ensure the Vol-Perp always tracks *at-the-money* volatility, the strike price \(K\) is not static.

- **Mechanism:**  
  At a fixed time each day (e.g., 08:00 UTC), the strike \(K\) is reset to the Time-Weighted Average Price (TWAP) of the underlying index over the preceding hour.

- **Process:**  
  At reset, all P&L from the old strike is realized and settled. Positions are then rolled forward to the new strike.

- **Benefit:**  
  This prevents the instrument from becoming a deep in-the-money directional product and concentrates all liquidity into a single, consistently relevant contract.

---

### 2.3. The Funding Rate: The Price of Volatility

The funding mechanism is the engine that prices volatility.

- **Principle:**  
  The long holder owns an instrument with positive Gamma (optionality) and must pay for it. The short holder is short Gamma and is compensated for this risk.

- **Calculation:**  
  The funding rate is derived from the premium of the Vol-Perp's traded **Mark Price** over its instantaneous **Intrinsic Value** \(I = c \cdot (S - K)^2\).

- **Economic Analogy:**  
  Funding paid by the long is a direct proxy for the **theta (time decay)** of a synthetic straddle. The long profits if realized volatility (price movement) outweighs the funding cost.

---

## 3. Risk Management & Margin Engine

The asymmetric risk profile requires a sophisticated margin system.

### 3.1. Margin Requirements

- **Long Positions:**  
  Defined-risk. The maximum loss is the premium paid plus accumulated funding costs. Margin requirements are therefore light; the initial premium payment acts as the primary collateral.

- **Short Positions:**  
  Undefined-risk. The seller faces unlimited, accelerating losses if the price moves significantly up *or* down.

- **Action Required:**  
  The exchange must implement a **SPAN-style stress-test margin system**. Margin will not be a simple percentage but will be calculated based on the maximum potential loss over a large, pre-defined range of price movements (e.g., +/- 15% or greater). This will result in significantly higher initial margin for shorts compared to linear perpetuals.

### 3.2. Liquidation Process

- **Longs:**  
  Liquidation risk is minimal, primarily relating to the depletion of account collateral from funding payments.

- **Shorts:**  
  Liquidation risk is extreme. Due to the quadratic nature of losses, margin can be depleted very quickly.

The liquidation engine must be robust, as the act of closing a large short position (by buying back contracts) can create a **Gamma Squeeze**, exacerbating losses and potentially creating slippage that could challenge the insurance fund.

---

## 4. Target Audience & Use Cases

1. **Volatility Speculators:**  
   Traders who wish to bet on price movement around specific events (e.g., CPI releases, network upgrades) without taking a directional view.

2. **Yield Generators:**  
   Market-neutral traders who believe volatility will be low can sell the Vol-Perp to continuously collect the funding rate as a source of yield.

3. **Hedgers:**  
   Sophisticated traders can use the Vol-Perp to hedge the Gamma exposure of their options portfolios.

4. **Market Makers & Arbitrageurs:**  
   Will provide liquidity by hedging their Vol-Perp exposure against the underlying spot asset and the listed options market.

---

## 5. Competitive Landscape & Unique Value Proposition

| Instrument              | Underlying Exposure                          | Delta-Neutral?       | Payoff Shape          | Use Case                                  |
| :---------------------- | :-------------------------------------------- | :------------------- | :-------------------- | :---------------------------------------- |
| **Volatility Perpetual** | **Realized Volatility** of a single asset    | **Yes (at strike)**  | Quadratic, centered at \(K\) | Pure ATM volatility trading               |
| **Squeeth (ETH²)**      | Realized Volatility of ETH                   | **No**               | Quadratic, centered at 0      | Leveraged directional bet                 |
| **VIX Futures**         | **Implied Volatility** of S&P 500            | Yes                  | Linear                 | Macro market hedge                        |
| **Straddle (Options)**  | Realized & Implied Volatility                | Yes (at strike)      | V-Shape                | Volatility trading (with expiry)          |

**Unique Value Proposition:**  
The Volatility Perpetual is the only proposed instrument that offers **perpetual, delta-neutral, pure realized volatility exposure for a single crypto asset** in a centralized, liquid market.

---

## 6. Summary of Benefits & Risks

### Benefits

- **Product-Market Fit:**  
  Fills a clear gap for pure volatility trading.

- **Capital Efficiency:**  
  Offers Gamma exposure without needing to post margin for the full notional of an options straddle.

- **Liquidity Concentration:**  
  The single floating-strike model avoids liquidity fragmentation.

- **Simplicity:**  
  Easier to understand and trade than a multi-leg options position.

### Risks & Mitigations

- **Short-Side Risk (High):**  
  Quadratic losses pose a significant risk to short-sellers and the exchange.  
  **Mitigation:** Robust, stress-test-based margin engine and aggressive liquidation thresholds.

- **Liquidation Cascade Risk (Medium):**  
  A "Gamma Squeeze" during a mass liquidation event.  
  **Mitigation:** Sizable insurance fund, strict position limits, and potential circuit breakers for the instrument during extreme volatility.

- **Complexity Risk (Low):**  
  The concept may be new to retail users.  
  **Mitigation:** Clear documentation, educational materials, and a user interface that clearly distinguishes it from linear perpetuals.

---

## Conclusion

The Volatility Perpetual represents a significant step forward in the evolution of crypto derivatives. By isolating Gamma into a tradable, perpetual instrument, it provides a powerful new tool for speculation and risk management.

While the risks, particularly on the short side, are substantial, they are manageable with a purpose-built and conservative risk engine. We recommend proceeding with a detailed technical specification and back-testing phase.

---

# Mark Price Specification for Vol-Perp

Below is a precise, modular specification for the **Mark Price** of the Vol-Perp, usable on-chain or off-chain and robust to manipulation.

---

## 1 — Goal (What Mark Price Must Do)

The Mark Price \(M_t\) should be:

- A fair, tradable instantaneous price for one unit of Vol-Perp at time \(t\).
- Anchored to intrinsic value
  \[
  I_t = c\,(S_t - K_t)^2.
  \]
- Add the premium for expected future variance over the funding interval \([t, t + \Delta t]\) (the “time value” of volatility).
- Include a risk premium / liquidity adjustment so funding pays shorts appropriately and prevents easy manipulation.
- Be computable from on-chain/off-chain data (spot TWAP, implied/forecast variance oracle, optional options-market anchor).

---

## 2 — Core Formula (Mathematical Specification)

Let:

- \(S_t\) = spot index price at time \(t\) (use robust TWAP/oracle).
- \(K_t\) = current strike (floating; reset policy defined elsewhere).
- \(c\) = contract scale parameter (maps squared-price units to contract units).
- \(\Delta t\) = funding interval over which funding is charged (e.g., 1 day = 86400s or \(1/365\) year).
- \(\mathbb{E}_t[\cdot]\) = expectation conditional on information at time \(t\).
- \(\text{Var}_t[S_{t+\Delta t}]\) = conditional variance of \(S\) at \(t + \Delta t\).
- \(\lambda \ge 0\) = risk premium / calibration factor.
- \(\phi \ge 0\) = liquidity / spread adjustment.

**Base Mark Price:**

\[
M_t = c\,\mathbb{E}_t\big[(S_{t+\Delta t} - K_t)^2\big] + \phi.
\]

Expand the expectation:

\[
\mathbb{E}_t\big[(S_{t+\Delta t} - K_t)^2\big]
= \underbrace{\text{Var}_t[S_{t+\Delta t}]}_{\text{variance term}}
+ \underbrace{\big(\mathbb{E}_t[S_{t+\Delta t}] - K_t\big)^2}_{\text{bias term}}.
\]

So:

\[
M_t = c\Big(\text{Var}_t[S_{t+\Delta t}] + (\mathbb{E}_t[S_{t+\Delta t}] - K_t)^2\Big) + \phi.
\]

If you assume zero drift (or hedging removes drift so \(\mathbb{E}_t[S_{t+\Delta t}] \approx S_t\)), the bias term collapses to \((S_t - K_t)^2\), and we get the intuitive split:

\[
\boxed{
M_t = c\,(S_t - K_t)^2 + c\,\text{Var}_t[S_{t+\Delta t}] + \phi
}
\]

i.e. **Intrinsic + Variance Premium + Adjustment**.

---

## 3 — Approximating the Variance Term

We need a practical expression for \(\text{Var}_t[S_{t+\Delta t}]\).

Two common options:

### A. Small-Time Diffusion (Lognormal Approximation)

If returns follow
\[
d \ln S = -\tfrac{1}{2}\sigma^2 dt + \sigma dW_t,
\]
then for short \(\Delta t\):

\[
\text{Var}_t[S_{t+\Delta t}] \approx S_t^2 \cdot \sigma_t^2 \cdot \Delta t,
\]

so

\[
M_t \approx c\,(S_t - K_t)^2 + c\,S_t^2\,\sigma_t^2\,\Delta t + \phi,
\]

where \(\sigma_t^2\) is expected instantaneous variance (annualized).

### B. Implied-Variance / Options-Integral (Preferred When Liquid Options Exist)

Compute the expected variance over \([t, t + \Delta t]\) from option prices (variance-swap style):

\[
\text{Var}_t^{imp}
= \frac{2}{\Delta t} \int_0^\infty \frac{P(K)}{K^2} \, dK
+ \frac{2}{\Delta t} \int_0^\infty \frac{C(K)}{K^2} \, dK,
\]

(standard replication formula; implement discretely). Then:

\[
M_t = c\,(S_t - K_t)^2 + c \big(S_t^2 \cdot \text{Var}_t^{imp} \cdot \Delta t\big) + \phi.
\]

Using implied variance anchors the mark to market consensus in options markets and helps resist gaming.

---

## 4 — Funding Rate from the Mark Price

Funding for period \(\Delta t\) should reflect the time value embedded in the mark price.

- **Intrinsic:**
  \[
  I_t = c\,(S_t - K_t)^2.
  \]

- **Time-Value / Premium:**
  \[
  V_t = M_t - I_t.
  \]

Per-unit funding rate over interval \(\Delta t\):

- Absolute funding per contract: each long pays \(V_t\) over the period.
- Or define a relative funding (percentage) if desired, e.g.
  \[
  \text{funding pct}
  = \frac{V_t}{I_t + \kappa}\cdot\frac{1}{\Delta t},
  \]
  where \(\kappa\) avoids division-by-zero.

Recommended: **absolute funding per contract** (plus a cap):

\[
\text{FundingPaid}_{t} =
\min\Big(\max\big(V_t,\,-F_{\max}\big),\,F_{\max}\Big),
\]

with \(F_{\max}\) chosen conservatively.

---

## 5 — Risk-Premium and Liquidity Adjustment

Set:

\[
\phi = \lambda \cdot c \cdot \text{VarAnchor}_t + \psi(\text{liquidity}),
\]

where:

- \(\lambda \ge 0\) is a scalar representing how much extra premium you want (compensates shorts beyond pure expectation), calibrated from historical realized vs implied variance.
- \(\psi(\cdot)\) is a small spread-increasing function of bid-ask / depth / time-of-day.

Operationally:

\[
\phi = c \cdot \lambda \cdot S_t^2 \cdot \sigma_{imp,t}^2 \cdot \Delta t + \text{spread},
\]

so total mark becomes:

\[
M_t = c\,(S_t - K_t)^2 + c\,S_t^2\,\sigma_{imp,t}^2\,\Delta t\,(1 + \lambda) + \text{spread}.
\]

---

## 6 — Practical Implementation Recipe (Step-by-Step)

**Inputs (oracles/feeds):**

- Spot index \(S_t\): robust TWAP (e.g., 1–5 minute TWAP aggregated across major venues).
- Strike \(K_t\): defined by contract (e.g., 1h TWAP at reset).
- Implied variance \(\sigma_{imp,t}^2\) over \(\Delta t\): from options-market oracle (preferred) or short-term historical vol model (e.g., EWMA).
- Liquidity metric: on-chain AMM depth or centralized-book depth.
- Calibration parameters: \(c, \lambda, \phi_{\min}, \phi_{\max}, F_{\max}\).

**Steps:**

1. Compute intrinsic:
   \[
   I_t = c\,(S_t - K_t)^2.
   \]

2. Compute variance premium:
   - If options available: compute variance-swap replication over \([t, t + \Delta t]\) (discrete integral).
   - Else: use \(S_t^2 \sigma_{imp,t}^2 \Delta t\).

3. Compute \(\phi\) (risk/liquidity adjustment) using liquidity and calibration.

4. Assemble:
   \[
   M_t = I_t + c \cdot \text{Var} + \phi.
   \]

5. Publish mark and compute funding:
   \[
   V_t = M_t - I_t.
   \]
   Charge funding periodically (e.g., hourly/daily) as \(V_t\), normalized to period if needed.

**Safeguards:**

- Funding caps per period (absolute and percentage).
- Max mark change per interval (limit how fast \(M_t\) can move).
- Dispute window / circuit breaker when inputs move beyond thresholds.

---

## 7 — Anti-Manipulation & Robustness Suggestions

- Use multi-sourced oracles for spot and implied variance (e.g., Deribit, Binance, on-chain index). Median-of-\(N\) reduces single-source manipulation.
- Use time-averaged inputs (e.g., 5–15 minute TWAP for spot, 15–60 minute for options) to raise attack cost.
- Require minimum liquidity depth: do not allow updates to \(\sigma_{imp}\) or mark if on-chain depth below threshold.
- Rate-limit mark updates: cap absolute and relative movement per minute/hour.
- Backstop liquidity: require insurance fund to cover \(>\!X\) days of expected worst-case funding shortfall.

---

## 8 — Example (Toy Numbers)

Assume:

- \(S_t = 50{,}000\), \(K_t = 50{,}000\) → intrinsic \(I_t = 0\) (ATM).
- \(c = 10^{-6}\).
- Annual implied vol \(\sigma_{imp} = 60\% = 0.6\).
- \(\Delta t = 1\) day \(\approx 1/365\) year.
- Ignore \(\phi\) for simplicity.

Variance term:

\[
\text{Var}
\approx S_t^2 \cdot \sigma_{imp}^2 \cdot \Delta t
= (50{,}000)^2 \cdot 0.6^2 \cdot \frac{1}{365}.
\]

Compute stepwise:

- \(50{,}000^2 = 2.5 \times 10^9\)
- \(0.6^2 = 0.36\)  
  Product \(\approx 9 \times 10^8\)
- Divide by 365 \(\Rightarrow \approx 2.47 \times 10^6\)

Multiply by \(c = 10^{-6}\):

\[
c \cdot \text{Var} \approx 2.47.
\]

So:

\[
M_t \approx 0 + 2.47
\]

contract units. Funding per day is \(\sim 2.47\) units (longs pay shorts), before adding \(\phi\). This shows why calibration of \(c\) is critical.

---

## 9 — Calibration Checklist (What the Product Team Must Set)

- \(c\) — contract scaling constant (map payoff units to account units).
- \(\Delta t\) — funding interval (hourly/daily).
- \(\sigma\) source — implied-variance oracle vs realized-variance forecast.
- \(\lambda\) — risk premium multiplier (calibrate with historical realized vs implied gap).
- \(\phi\) bounds — min/max liquidity adjustment.
- Funding caps and mark movement caps.
- Oracle sources & aggregation method (median, trimmed mean, etc.).
- Emergency circuit-break thresholds.

---

## 10 — Closing / Next Steps

Possible next artifacts:

- Concrete pseudo-code for on-chain mark-calculation (including data structures and oracle calls).
- Variance-from-options implementation (discrete replication formula with summation over strikes plus interpolation).
- Calibration procedure for \(\lambda\) and \(c\) for BTC/ETH using historical realized/implied vol.
- Liquidation & funding simulation showing how funding moves for sample shocks (toy Monte Carlo).

```

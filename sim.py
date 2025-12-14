from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional
import math
import time


# ==========
# 1. Config Types
# ==========

@dataclass
class VolPerpMarketConfig:
    """
    Static configuration for a single Volatility Perpetual (Vol-Perp) market.

    This mirrors the whitepaper-level design:

        P(S) = c * (S - K)^2

    where:
      - S is the spot index of a single underlying asset (e.g., BTC, ETH),
      - K is a floating strike, reset once per day via TWAP,
      - c is a contract scale factor mapping squared price to contract currency units.
    """
    symbol: str  # e.g. "BTC-USD"
    c: float  # scaling coefficient in P(S) = c * (S - K)^2
    funding_interval_seconds: int  # Δt, e.g. 86400 for 1 day
    reset_interval_seconds: int  # e.g. 86400 for daily strike reset
    f_max: float  # maximum absolute funding per contract per interval
    lambda_risk_premium: float  # λ, risk premium multiplier
    spread_min: float = 0.0  # minimum liquidity/spread adjustment
    spread_max: float = 0.0  # maximum liquidity/spread adjustment
    maintenance_margin_ratio_short: float = 0.3
    initial_margin_ratio_short: float = 0.5
    maintenance_margin_ratio_long: float = 0.05
    initial_margin_ratio_long: float = 0.1


# ==========
# 2. State Types
# ==========

@dataclass
class StrikeState:
    """
    State related to the floating strike K.

    current_strike: K_t
    previous_strike: K_{t-}
    last_reset_ts: last time K was reset (UNIX timestamp).
    """
    current_strike: float
    previous_strike: float
    last_reset_ts: int
    epoch: int = 0  # increments at each reset (used for lazy PnL realization)


@dataclass
class FundingState:
    """
    Funding state tracks how much time-value (V_t) has been accumulated.

    We adopt a global funding index pattern:
      - global_funding_index: cumulative funding per unit position since inception.
      - last_funding_ts: last time funding was updated.

    A position stores its own 'funding_index' snapshot to compute its share of funding.
    """
    global_funding_index: float = 0.0
    last_funding_ts: int = 0


@dataclass
class MarketState:
    """
    Dynamic state for the Vol-Perp market.

    mark_price: M_t (fair price including variance premium and adjustments).
    intrinsic_price: I_t = c * (S_t - K_t)^2.
    variance_term: c * Var_t[S_{t+Δt}] (already scaled by c for convenience).
    phi: liquidity / risk adjustment at time t.
    spot: S_t (spot index).
    """
    spot: float
    mark_price: float
    intrinsic_price: float
    variance_term: float
    phi: float
    strike: StrikeState
    funding: FundingState
    last_oracle_update_ts: int


@dataclass
class Position:
    """
    A single trader's position in the Vol-Perp.

    size > 0: long Vol-Perp (long Gamma, pays funding).
    size < 0: short Vol-Perp (short Gamma, receives funding).
    margin_balance: collateral in quote currency.
    realized_pnl: PnL crystallized so far.
    funding_index: snapshot of global funding index when last settled.
    strike_epoch: strike epoch at which this position was last fully realized.
    """
    size: float
    margin_balance: float
    realized_pnl: float = 0.0
    funding_index: float = 0.0
    strike_epoch: int = 0


@dataclass
class VolPerpMarket:
    """
    High-level container for a Vol-Perp market.

    This is a reference semantics object: it defines how state evolves given spot,
    implied vol, and time. It is suitable for simulation/backtesting or driving an
    on-chain implementation.
    """
    config: VolPerpMarketConfig
    state: MarketState
    positions: Dict[str, Position] = field(default_factory=dict)  # keyed by trader_id

    # ==========
    # 3. Core Pricing Functions
    # ==========

    @staticmethod
    def intrinsic_price(c: float, spot: float, strike: float) -> float:
        """
        I_t = c * (S_t - K_t)^2
        """
        return c * (spot - strike) ** 2

    @staticmethod
    def variance_term_from_implied(
        c: float,
        spot: float,
        sigma_annual: float,
        funding_interval_seconds: int,
    ) -> float:
        """
        Compute the variance term c * Var_t[S_{t+Δt}] using a lognormal approximation.

        Assuming:
            d ln S = -0.5 * σ^2 dt + σ dW_t

        For small Δt:
            Var_t[S_{t+Δt}] ~ S_t^2 * σ^2 * Δt

        where:
            σ is annualized vol,
            Δt is measured in years.

        We return c * Var_t, already scaled.
        """
        if sigma_annual < 0:
            raise ValueError("sigma_annual must be non-negative")

        delta_t_years = funding_interval_seconds / (365.0 * 24 * 3600.0)
        var_term = (spot ** 2) * (sigma_annual ** 2) * delta_t_years
        return c * var_term

    @staticmethod
    def phi_adjustment(
        c: float,
        var_anchor: float,
        lambda_risk_premium: float,
        liquidity_spread: float,
    ) -> float:
        """
        Risk-premium and liquidity adjustment:

            φ = λ * c * VarAnchor + liquidity_spread

        where:
          - VarAnchor is typically S_t^2 * σ_imp^2 * Δt
          - liquidity_spread is a small positive or zero value
        """
        return lambda_risk_premium * var_anchor + liquidity_spread

    @classmethod
    def compute_mark_price(
        cls,
        config: VolPerpMarketConfig,
        spot: float,
        strike: float,
        sigma_annual: float,
        liquidity_spread: float = 0.0,
    ) -> MarketState:
        """
        Compute a fresh MarketState from inputs:

            I_t = c * (S_t - K_t)^2
            VarTerm = c * S_t^2 * σ^2 * Δt
            φ = λ * c * S_t^2 * σ^2 * Δt + liquidity_spread
            M_t = I_t + VarTerm + φ

        This does not modify the existing state; it constructs a new MarketState
        object suitable for updating the live market.
        """
        c = config.c

        # Intrinsic
        intrinsic = cls.intrinsic_price(c, spot, strike)

        # Variance term (already scaled by c)
        var_term = cls.variance_term_from_implied(
            c=c,
            spot=spot,
            sigma_annual=sigma_annual,
            funding_interval_seconds=config.funding_interval_seconds,
        )

        # Risk-premium anchor (here we use VarTerm / c as VarAnchor, but you can
        # choose another convention; this keeps semantics simple).
        var_anchor = var_term  # already scaled by c; consistent with phi definition
        phi = cls.phi_adjustment(
            c=c,
            var_anchor=var_anchor,
            lambda_risk_premium=config.lambda_risk_premium,
            liquidity_spread=liquidity_spread,
        )

        mark_price = intrinsic + var_term + phi

        now_ts = int(time.time())
        strike_state = StrikeState(
            current_strike=strike,
            previous_strike=strike,
            last_reset_ts=now_ts,
            epoch=0,
        )
        funding_state = FundingState(
            global_funding_index=0.0,
            last_funding_ts=now_ts,
        )

        return MarketState(
            spot=spot,
            mark_price=mark_price,
            intrinsic_price=intrinsic,
            variance_term=var_term,
            phi=phi,
            strike=strike_state,
            funding=funding_state,
            last_oracle_update_ts=now_ts,
        )

    # ==========
    # 4. Funding Logic
    # ==========

    def update_funding(self, now_ts: Optional[int] = None) -> None:
        """
        Update global funding index using the current mark and intrinsic prices.

        Funding per contract for the period is:
            V_t = M_t - I_t

        We clamp V_t to [-F_max, +F_max], and add this to global_funding_index.

        Long positions (size > 0) pay V_t * size.
        Short positions (size < 0) receive V_t * |size| (i.e. pay negative).

        This function does NOT directly touch individual positions; they
        settle funding lazily via `settle_funding(trader_id)`.
        """
        if now_ts is None:
            now_ts = int(time.time())

        # Optionally, ensure we only update funding at discrete intervals
        # based on config.funding_interval_seconds
        dt = now_ts - self.state.funding.last_funding_ts
        if dt <= 0:
            return

        # Time-value component
        V_t = self.state.mark_price - self.state.intrinsic_price

        # Clamp funding
        f_max = self.config.f_max
        V_t_clamped = max(min(V_t, f_max), -f_max)

        # For simplicity, we treat funding as "per funding interval", not scaled by dt/funding_interval.
        # If you want continuous accrual, you can scale V_t_clamped by dt / funding_interval_seconds.
        self.state.funding.global_funding_index += V_t_clamped
        self.state.funding.last_funding_ts = now_ts

    def settle_funding(self, trader_id: str) -> None:
        """
        Bring a trader's position funding up-to-date, transferring funding to/from margin.

        Funding payout for a position of size q is:
            funding_pnl = (global_index - position.funding_index) * q

        Longs (q > 0) pay funding (funding_pnl usually negative), shorts (q < 0)
        receive funding (funding_pnl usually positive), depending on sign of V_t.
        """
        pos = self.positions.get(trader_id)
        if pos is None or pos.size == 0:
            return

        g_index = self.state.funding.global_funding_index
        delta_index = g_index - pos.funding_index
        if delta_index == 0:
            return

        funding_pnl = delta_index * pos.size  # size can be +/-; sign handles direction
        pos.margin_balance += funding_pnl
        pos.realized_pnl += funding_pnl
        pos.funding_index = g_index

    # ==========
    # 5. Daily Strike Reset (Lazy P&L Realization)
    # ==========

    def can_reset_strike(self, now_ts: Optional[int] = None) -> bool:
        if now_ts is None:
            now_ts = int(time.time())
        return now_ts - self.state.strike.last_reset_ts >= self.config.reset_interval_seconds

    def reset_strike(self, new_strike: float, now_ts: Optional[int] = None) -> None:
        """
        Perform a "daily" strike reset.

        Conceptually, at reset:
          - Old P&L from the previous strike epoch is realized.
          - Strike is set to K_new.
          - Positions are rolled forward to the new epoch.

        For scalability, we don't loop over all positions here. Instead:
          - We increment strike.epoch.
          - Each position stores the epoch at which it was last fully realized.
          - We realize strike-related P&L lazily when a position is next touched.

        This function updates global state and increments the epoch; the function
        `realize_strike_pnl(trader_id, spot)` encodes how to do lazy P&L realization
        per position.
        """
        if now_ts is None:
            now_ts = int(time.time())
        if not self.can_reset_strike(now_ts):
            raise RuntimeError("Reset interval has not elapsed")

        self.state.strike.previous_strike = self.state.strike.current_strike
        self.state.strike.current_strike = new_strike
        self.state.strike.last_reset_ts = now_ts
        self.state.strike.epoch += 1

        # In a full implementation, you might also:
        #  - snapshot some global reference price or index at reset
        #  - update mark/intrinsic after the new strike is applied

    def realize_strike_pnl(self, trader_id: str, spot: float) -> None:
        """
        Lazily realize P&L for a position due to strike changes.

        High-level idea:
          - For each strike epoch change, a position's payoff changes from
              P_old(S) = c * (S - K_old)^2
            to
              P_new(S) = c * (S - K_new)^2
          - The 'difference' corresponds to P&L that should be crystallized.

        However, directly applying this at the time of reset for all positions
        is not scalable. Instead, we:

          - Track position.strike_epoch (the epoch at which we last realized P&L).
          - When a position is next touched, we compute cumulative P&L from all
            missed epochs using spot and the old/current strikes.

        For simplicity, this reference spec currently realizes P&L only from the
        *last* epoch change. For multi-epoch gaps, you would generalize using a
        historical record of K per epoch.

        NOTE: This is a spec-level skeleton; in a full implementation you must
        clearly define how P&L accumulates across epochs and how to store
        historical K[e] values.
        """
        pos = self.positions.get(trader_id)
        if pos is None or pos.size == 0:
            return

        current_epoch = self.state.strike.epoch
        if pos.strike_epoch == current_epoch:
            return  # already up-to-date with current strike

        # For now, assume we only missed exactly one epoch.
        K_old = self.state.strike.previous_strike
        K_new = self.state.strike.current_strike
        c = self.config.c

        # P_old(S) and P_new(S) per contract
        P_old = c * (spot - K_old) ** 2
        P_new = c * (spot - K_new) ** 2

        # Difference in payoff per contract; multiplied by position size
        # to get P&L, crystallized into realized_pnl and margin.
        delta_P = P_new - P_old
        pnl = delta_P * pos.size

        pos.margin_balance += pnl
        pos.realized_pnl += pnl
        pos.strike_epoch = current_epoch

    # ==========
    # 6. Basic Position Operations (Open/Close)
    # ==========

    def open_position(self, trader_id: str, size: float, margin_deposit: float) -> None:
        """
        Open or modify a position.

        For spec purposes:
          - We settle funding and strike P&L first,
          - Then update position size and margin,
          - Then run a margin check.

        Margin rules here are simplified (linear in notional).
        """
        if size == 0:
            raise ValueError("Position size must be non-zero")

        # Ensure market state is reasonably fresh
        spot = self.state.spot

        # Lazy updates
        self.update_funding()
        self.realize_strike_pnl(trader_id, spot=spot)
        self.settle_funding(trader_id)

        pos = self.positions.get(trader_id)
        if pos is None:
            pos = Position(size=0.0, margin_balance=0.0)
            pos.funding_index = self.state.funding.global_funding_index
            pos.strike_epoch = self.state.strike.epoch
            self.positions[trader_id] = pos

        pos.size += size
        pos.margin_balance += margin_deposit

        # TODO: enforce initial margin requirement via a proper risk function
        if not self._passes_initial_margin_check(pos, spot):
            raise RuntimeError("Insufficient margin to open position")

    def close_position(self, trader_id: str, size_to_close: Optional[float] = None) -> None:
        """
        Close part or all of a position.

        If size_to_close is None, close the entire position.
        Realized P&L is handled by:
          - strike P&L realization,
          - funding settlement,
          - plus any mark-to-market logic you want to implement.
        """
        pos = self.positions.get(trader_id)
        if pos is None or pos.size == 0:
            return

        spot = self.state.spot

        # Lazy updates
        self.update_funding()
        self.realize_strike_pnl(trader_id, spot=spot)
        self.settle_funding(trader_id)

        if size_to_close is None:
            size_to_close = pos.size

        if abs(size_to_close) > abs(pos.size):
            raise ValueError("Cannot close more than current position size")

        # For spec simplicity, we assume close at current mark_price
        # and realize MTM PnL based on mark.
        q = size_to_close
        price = self.state.mark_price

        # MTM PnL = q * (price - some reference price).
        # Here we don't track entry price; a full implementation should.
        # We leave MTM realization as a TODO and only adjust position size.
        pos.size -= q

        # TODO: add MTM PnL, adjust margin_balance / realized_pnl accordingly

        if pos.size == 0 and pos.margin_balance < 0:
            raise RuntimeError("Negative margin after closing; liquidate or reject")

    # ==========
    # 7. Margin & Liquidation Skeleton
    # ==========

    def _passes_initial_margin_check(self, pos: Position, spot: float) -> bool:
        """
        Simplified margin rule:

        - For shorts (size < 0): initial margin must be at least
            initial_margin_ratio_short * |size| * notional_unit(spot)
        - For longs (size > 0): initial margin must be at least
            initial_margin_ratio_long * |size| * notional_unit(spot)

        notional_unit(spot) is a proxy for worst-case price move.
        In a full implementation, you would use scenario-based
        (SPAN-like) quadratic loss estimates over a stress range.
        """
        q = pos.size
        notional_unit = spot  # simplification: one contract ~ 1 * spot unit
        if q < 0:
            required = self.config.initial_margin_ratio_short * abs(q) * notional_unit
        else:
            required = self.config.initial_margin_ratio_long * abs(q) * notional_unit

        return pos.margin_balance >= required

    def _passes_maintenance_margin_check(self, pos: Position, spot: float) -> bool:
        """
        Simplified maintenance margin rule; same structure as initial margin
        but with lower ratios.
        """
        q = pos.size
        notional_unit = spot
        if q < 0:
            required = self.config.maintenance_margin_ratio_short * abs(q) * notional_unit
        else:
            required = self.config.maintenance_margin_ratio_long * abs(q) * notional_unit

        return pos.margin_balance >= required

    def check_and_liquidate(self, trader_id: str) -> None:
        """
        Example liquidation hook.

        - Settle funding and strike P&L.
        - Check maintenance margin.
        - If fails, mark the position for liquidation.
        - For now, we simply zero out the position and treat all residual margin
          as realized; in a real system, you would:
            - close at oracle/mark price with slippage,
            - pay liquidator incentive,
            - send remainder to insurance/protocol or back to trader.
        """
        pos = self.positions.get(trader_id)
        if pos is None or pos.size == 0:
            return

        spot = self.state.spot
        self.update_funding()
        self.realize_strike_pnl(trader_id, spot=spot)
        self.settle_funding(trader_id)

        if self._passes_maintenance_margin_check(pos, spot):
            return

        # Liquidate (very simplified)
        # TODO: implement proper liquidation price and penalty.
        pos.size = 0.0
        # pos.margin_balance could be split among trader, liquidator, insurance, etc.


# ==========
# 8. Example: Initializing a Market from Scratch
# ==========

def create_example_market() -> VolPerpMarket:
    """
    Create a toy Vol-Perp market instance for BTC with arbitrary parameters.
    Useful as a starting point for simulations or unit tests.
    """
    config = VolPerpMarketConfig(
        symbol="BTC-USD",
        c=1e-6,
        funding_interval_seconds=86400,
        reset_interval_seconds=86400,
        f_max=10.0,  # cap funding per contract per day
        lambda_risk_premium=0.1,
        spread_min=0.0,
        spread_max=0.0,
        maintenance_margin_ratio_short=0.3,
        initial_margin_ratio_short=0.5,
        maintenance_margin_ratio_long=0.05,
        initial_margin_ratio_long=0.1,
    )

    # Assume initial spot and strike are equal → intrinsic = 0.
    initial_spot = 50_000.0
    initial_strike = 50_000.0
    sigma_annual = 0.6  # 60% implied vol

    state = VolPerpMarket.compute_mark_price(
        config=config,
        spot=initial_spot,
        strike=initial_strike,
        sigma_annual=sigma_annual,
        liquidity_spread=0.0,
    )

    return VolPerpMarket(config=config, state=state)


if __name__ == "__main__":
    # Tiny sanity check / demo
    market = create_example_market()
    print("Symbol:", market.config.symbol)
    print("Initial spot:", market.state.spot)
    print("Initial strike:", market.state.strike.current_strike)
    print("Initial intrinsic:", market.state.intrinsic_price)
    print("Initial mark:", market.state.mark_price)

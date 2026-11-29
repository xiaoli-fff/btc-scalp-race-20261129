"""BTC scalp-race bot: 90-bar momentum trend follower with laddered entries.

Strategy (all integer arithmetic, fully deterministic):
  - Track closes of CBBTC. Entry when the 90-bar return exceeds +80 bps:
    buy the full cash in up to 10 equal tranches of >= $100 each.
  - Exit the whole position (in tranches sized >= $100 of value each) when
    either the 90-bar return falls below -50 bps, or the position is worth
    >= 1% over its cost (take profit, then re-enter if momentum persists).
  - Fills land one bar after the decision, at the next bar's open, so the
    signal is always computed on closed bars only. No clock, no randomness,
    no network, no files: two runs on the same bars give the same orders.
  - max_slippage_bps 100 (1% past the latest close) on every order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

SYMBOL = "CBBTC"
USDC = 1_000_000  # quote units per USDC
MIN_NOTIONAL = 100 * USDC  # every buy spends at least $100; every sell is worth at least $100
MAX_TRANCHES = 10
MAX_SLIPPAGE_BPS = 100

MOM_N = 90            # momentum lookback, bars
MOM_ENTRY_BPS = 80    # enter when the 90-bar return exceeds +80 bps
MOM_EXIT_BPS = -50    # exit when the 90-bar return falls below -50 bps
TP_BPS = 100          # take profit at +1% over cost (100 bps)


class MomentumWindow:
    """Rolling close history; answers the lookback return in basis points."""

    def __init__(self, lookback):
        self._lookback = lookback
        self._closes = []

    def add(self, close):
        self._closes.append(close)

    @property
    def ready(self):
        """True once more than `lookback` closes have been seen."""
        return len(self._closes) > self._lookback

    def return_bps(self, close):
        """(close - close N bars ago) / close N bars ago, integer-truncated toward zero."""
        then = self._closes[-1 - self._lookback]
        return (close - then) * 10_000 // then


class OrderFactory:
    """Builds the order dicts the driver expects, one shape per side."""

    @staticmethod
    def buy(notional):
        return {"side": "buy", "symbol": SYMBOL,
                "notional_quote_units": notional, "max_slippage_bps": MAX_SLIPPAGE_BPS}

    @staticmethod
    def sell(qty):
        return {"side": "sell", "symbol": SYMBOL,
                "qty": qty, "max_slippage_bps": MAX_SLIPPAGE_BPS}


def _tranche_count(whole, floor):
    """How many tranches of at least `floor` fit in `whole`, capped at MAX_TRANCHES."""
    return min(MAX_TRANCHES, whole // floor)


def _whole_usdc(units):
    """Round a quote amount down to whole USDC."""
    return (units // USDC) * USDC


def build_entry_orders(state):
    """Up to 10 equal buys splitting the whole cash, each >= $100."""
    cash = state.cash
    n = _tranche_count(cash, MIN_NOTIONAL)
    if n <= 0:
        return []
    # Whole-USDC tranche so the total never exceeds the cash on hand.
    tranche = _whole_usdc(cash // n)
    if tranche < MIN_NOTIONAL:
        return []
    return [OrderFactory.buy(tranche) for _ in range(n)]


def build_exit_orders(state, held):
    """Split the whole position into tranches each worth >= $100 at the close."""
    qty = held.qty
    value = state.value(SYMBOL, qty)
    n = _tranche_count(value, MIN_NOTIONAL)
    if n <= 0:
        # Position too small to split: sell it whole (empties it, so the
        # minimum does not apply).
        return [OrderFactory.sell(qty)]
    base, rem = divmod(qty, n)
    return [OrderFactory.sell(base + (1 if i < rem else 0))
            for i in range(n) if base + (1 if i < rem else 0) > 0]


def _should_exit(window, close, state, held):
    """Exit on momentum reversal, or on take profit over cost."""
    if window.ready and window.return_bps(close) < MOM_EXIT_BPS:
        return True
    value = state.value(SYMBOL, held.qty)
    return value * 10_000 >= held.cost * (10_000 + TP_BPS)


window = MomentumWindow(MOM_N)


def on_batch(state, batch):
    close = state.close(SYMBOL)
    if close is None:
        return []
    window.add(close)
    if state.warming_up:
        return []
    held = state.positions.get(SYMBOL)
    if held is not None and held.qty > 0:
        return build_exit_orders(state, held) if _should_exit(window, close, state, held) else []
    # No position: enter on a strong 90-bar momentum burst.
    if window.ready and window.return_bps(close) > MOM_ENTRY_BPS:
        return build_entry_orders(state)
    return []


makefun_bars.run(on_batch)

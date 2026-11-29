"""Trend bot for make.fun btc-race-24h-20261130-0200 (bars-replay/v1).

Trades Coinbase Wrapped BTC (CBBTC) against USDC, one-minute bars, long only,
starting from 1,000 USDC of paper money. The bot speaks agent-fun/bars-replay/v1
on stdin/stdout through the kit's Python shim (vendor/makefun_bars.py).

Strategy, from first principles: a slow trend filter. The bot tracks a fast
EMA (24 bars) and a slow EMA (144 bars) of the one-minute closes. It goes long
with (nearly) all its cash when the fast EMA rises above the slow EMA by more
than 5 bps, and it exits the whole position when the fast EMA falls back below
the slow EMA by more than 5 bps. The 5 bps hysteresis band keeps the bot from
whipsawing on flat bars, and the long slow EMA keeps it out of the one-minute
noise: every round trip pays about 26 bps in fee, slippage and price impact,
so a trade has to catch a real multi-hour move to pay.

While long, a trailing stop also exits if the close falls 300 bps (3%) below
the highest close seen since entry, as protection against a sharp drop while
the slow EMA is still catching up. No take-profit: a trend that keeps running
is left to run, and the window's final flatten sells whatever is held.

Everything is deterministic: no wall clock, no randomness, no network, no
environment reads. The only state is the two EMAs, the bar count and the
trailing-stop peak, all derived from the bars the harness sends. Two runs on
the same data therefore produce the same replies byte for byte.

Orders: at most one order per batch, a buy sized at 99.5% of cash (leaving a
hair for integer rounding so the order never exceeds the cash held) or a sell
of the whole position, both with max_slippage_bps 150. The largest one-minute
move in the published dev window was about 102 bps, so a 150 bps band accepts
every ordinary fill and only refuses a fill after an extreme gap.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# EMA lengths, in one-minute bars.
FAST_BARS = 24
SLOW_BARS = 144

# Entry/exit hysteresis, in basis points around the slow EMA.
EPS_BPS = 5

# Trailing stop: exit when the close falls this far below the highest close
# seen since entry, in basis points.
TRAIL_BPS = 300

# Largest move from the latest close an order accepts, in basis points.
MAX_SLIPPAGE_BPS = 150

# Fraction of cash a buy spends (the rest stays as rounding headroom).
BUY_FRACTION = 0.995


class TrendBot:
    """Keeps the two EMAs, the bar count and the trailing-stop peak."""

    def __init__(self):
        self.fast_ema = None
        self.slow_ema = None
        self.bars_seen = 0
        self.peak_close = None

    def _update(self, close):
        fast_k = 2.0 / (FAST_BARS + 1)
        slow_k = 2.0 / (SLOW_BARS + 1)
        if self.fast_ema is None:
            self.fast_ema = float(close)
        else:
            self.fast_ema = close * fast_k + self.fast_ema * (1.0 - fast_k)
        if self.slow_ema is None:
            self.slow_ema = float(close)
        else:
            self.slow_ema = close * slow_k + self.slow_ema * (1.0 - slow_k)
        self.bars_seen += 1

    def on_batch(self, state, batch):
        bar = state.latest.get(SYMBOL)
        if bar is None:
            # No bar for this symbol this minute (a gap): nothing to decide.
            return []
        close = int(bar["c"])
        # Feed every bar into the EMAs, warm-up bars included: they are
        # history to build from, even though orders decided on one are
        # rejected, so the bot never trades during warm-up.
        self._update(close)
        if state.warming_up:
            return []
        if self.bars_seen <= SLOW_BARS:
            # Not enough history for the slow EMA to mean anything yet.
            return []

        holding = state.positions.get(SYMBOL)
        holding_qty = holding.qty if holding is not None else 0
        if holding_qty <= 0:
            self.peak_close = None
            # Enter when the fast EMA is clearly above the slow one.
            if self.fast_ema > self.slow_ema * (1.0 + EPS_BPS / 10000.0):
                room = state.weight_room(SYMBOL)
                notional = int(state.cash * BUY_FRACTION)
                notional = min(notional, room)
                if notional >= 1_000_000:  # at least 1 USDC, the minimum
                    return [{
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": notional,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }]
            return []

        # Holding: track the highest close since entry for the trailing stop.
        if self.peak_close is None or close > self.peak_close:
            self.peak_close = close
        exit_cross = self.fast_ema < self.slow_ema * (1.0 - EPS_BPS / 10000.0)
        exit_trail = close < self.peak_close * (1.0 - TRAIL_BPS / 10000.0)
        if exit_cross or exit_trail:
            self.peak_close = None
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": holding_qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []


def main():
    bot = TrendBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
